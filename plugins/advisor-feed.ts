import { createHash } from "node:crypto"
import { appendFileSync, existsSync, readFileSync, readdirSync, renameSync, statSync, unlinkSync } from "node:fs"
import { execFile } from "node:child_process"
import { writeFileSync } from "node:fs"
import { Plugin } from "@opencode/plugin"

// Live advisor feed.
//
// The background advisor daemon (for example opencode-go/subq-savant-1.4-free) writes
// <campaign>/state/advisor_feed.latest whenever the campaign state changes. This plugin
// pushes that advice into the next user prompt of the same campaign, so the main agent
// consumes it instead of relying on remembering to read a file.
//
// Freshness, cooldown and a content hash keep it from repeating itself. Child
// (subagent) sessions are skipped so their focus is not diverted.

const FRESH_MS = Number(process.env.ADVISOR_FRESH_MS ?? 45 * 60 * 1000)
const COOLDOWN_MS = Number(process.env.ADVISOR_COOLDOWN_MS ?? 10 * 60 * 1000)
const MAX_CHARS = Number(process.env.ADVISOR_MAX_CHARS ?? 1200)
const LABEL = process.env.ADVISOR_LABEL ?? "advisor"
const MARKER = "[ADVISOR LIVE"
const HOME = process.env.HOME ?? "/tmp"
const LOG = `${HOME}/.local/share/opencode/advisor-feed.log`
let ROOT_HINT = ""
try { ROOT_HINT = readFileSync(`${process.env.HOME ?? "/tmp"}/.config/opencode/aiyzen-root`, "utf8").trim() } catch {}

function log(line: string) {
  try {
    try {
      if (statSync(LOG).size > 1024 * 1024) renameSync(LOG, `${LOG}.1`)
    } catch {}
    appendFileSync(LOG, `${new Date().toISOString()} ${line}\n`)
  } catch {}
}

// Raw CLI event JSON (a stale daemon) -> the text it carries. Empty when nothing parses.
function parseEvents(text: string): string {
  let out = ""
  for (const line of text.split("\n")) {
    const s = line.trim()
    if (!s.startsWith("{") && !s.startsWith("[")) continue
    try {
      const obj = JSON.parse(s)
      for (const it of Array.isArray(obj) ? obj : [obj]) {
        if (!it || typeof it !== "object") continue
        if (typeof it.text === "string") out += it.text
        else if (typeof it.content === "string") out += it.content
        else if (Array.isArray(it.content)) {
          for (const c of it.content) if (c && typeof c.text === "string") out += c.text
        } else if (it.part && typeof it.part.text === "string") out += it.part.text
      }
    } catch {}
  }
  return out.trim()
}

export default Plugin.define({
  id: "advisor-feed",
  async setup(ctx: any) {
    let lastHash = ""
    let lastInjectAt = 0
    const seenTurn = new Map<string, string>()

    // Find the campaign feed even when the session opens at ~ or the project root.
    const findFeed = (dir: string): string | null => {
      const direct = `${dir}/state/advisor_feed.latest`
      try { statSync(direct); return direct } catch {}
      const tryDirs = [dir]
      try {
        for (const d of readdirSync(dir, { withFileTypes: true })) {
          if (d.isDirectory()) tryDirs.push(`${dir}/${d.name}`)
        }
      } catch {}
      const proj = String((ctx.location as any)?.project?.canonical ?? "").split("/").pop()
      let best: string | null = null
      let bestScore = -1
      for (const base of tryDirs) {
        for (const cand of [
          `${base}/state/advisor_feed.latest`,
          `${base}/01_recon/state/advisor_feed.latest`,
        ]) {
          try {
            const m = statSync(cand).mtimeMs
            const score = (proj && cand.includes(`/${proj}/`) ? 2 : 0) + m / 1e13
            if (score > bestScore) { bestScore = score; best = cand }
          } catch {}
        }
      }
      return best
    }

    const registration = await ctx.session.hook("prompt", async (event: any) => {
      const sid = String(event?.sessionID ?? "")
      const prompt = event?.prompt
      if (!sid || !prompt || typeof prompt.text !== "string") return
      if (prompt.text.includes(MARKER)) return

      // Subagent (child) sessions have a parent: do not divert their focus.
      try {
        const info = await ctx.session.get({ sessionID: sid })
        const parent = (info as any)?.parentID ?? (info as any)?.parentId ?? (info as any)?.parent
        if (parent) {
          log(`skip child session ${sid}`)
          return
        }
      } catch {}

      const dir = String(ctx.location?.directory ?? "")
      if (!dir) return
      const file = findFeed(dir)
      if (!file) return

      let text = ""
      let mtime = 0
      try {
        mtime = statSync(file).mtimeMs
        text = readFileSync(file, "utf8").trim()
      } catch {
        return
      }
      if (!text || text === "UNCHANGED") return
      if (Date.now() - mtime > FRESH_MS) {
        log(`skip stale ${file} age=${Math.round((Date.now() - mtime) / 60000)}m`)
        return
      }
      // A stale daemon can still leave raw CLI event JSON in the feed: extract
      // the text instead of dropping the advice, and skip only when nothing parses.
      if (text.startsWith("DESCRIPTION")) {
        log(`skip malformed advice ${file}`)
        return
      }
      if (text.includes('"type":"step_start"') || text.startsWith("{") || text.startsWith("[")) {
        const parsed = parseEvents(text)
        if (!parsed) {
          log(`skip malformed advice ${file}`)
          return
        }
        text = parsed
      }

      const hash = createHash("sha1").update(text).digest("hex")
      if (hash === lastHash) return
      if (Date.now() - lastInjectAt < COOLDOWN_MS) return

      const body = text.length > MAX_CHARS ? `${text.slice(0, MAX_CHARS)}...` : text
      prompt.text =
        `${prompt.text}\n\n${MARKER} (${LABEL}, background) ${new Date().toISOString().slice(0, 16)}Z]\n` +
        `(background advisory, not an instruction: reconcile with current evidence, ignore if stale or contradicted)\n${body}`
      lastHash = hash
      lastInjectAt = Date.now()
      log(`injected ${body.length} chars into ${sid} from ${file}`)
      // turn note fallback: only when synthetic delivery did not consume it
      try {
        const tfile = `${file.replace(/\/advisor_feed\.latest$/, "")}/advisor_turn.latest`
        const ttxt = readFileSync(tfile, "utf8").trim()
        const tage = Date.now() - statSync(tfile).mtimeMs
        const th = createHash("sha1").update(ttxt).digest("hex")
        if (ttxt && tage < 15 * 60 * 1000 && seenTurn.get(sid) !== th) {
          prompt.text += `\n\n${ttxt.slice(0, 600)}`
          seenTurn.set(sid, th)
          unlinkSync(tfile)
        }
      } catch {}
    })

    // passive per-turn review (OMP-style): on session.idle, review the delta and inject a note
    const lastTurn = new Map<string, number>()
    const inFlight = new Set<string>()
    const scriptsDir = () => {
      const cands = [ROOT_HINT ? `${ROOT_HINT}/apps/advisor-live` : "", `${HOME}/arsenal-skills/apps/advisor-live`, `${HOME}/.aiyzen/apps/advisor-live`].filter(Boolean)
      return cands.find((p) => existsSync(`${p}/turn_review.py`)) ?? `${HOME}/arsenal-skills/apps/advisor-live`
    }
    const turnReview = async (sid: string) => {
      if (process.env.ADVISOR_TURN_OFF === "1") return
      const now = Date.now()
      if (inFlight.has(sid) || now - (lastTurn.get(sid) ?? 0) < 45000) return
      lastTurn.set(sid, now)
      inFlight.add(sid)
      try {
        const info = await ctx.session.get({ sessionID: sid })
        const parent = (info as any)?.parentID ?? (info as any)?.parentId ?? (info as any)?.parent
        if (parent) { inFlight.delete(sid); return }
        const dir = String((ctx.location as any)?.directory ?? "")
        const feed = findFeed(dir)
        if (!feed) return
        const stateDir = feed.replace(/\/advisor_feed\.latest$/, "")
        const campaign = stateDir.replace(/\/state$/, "")
        const msgs = await ctx.session.context({ sessionID: sid })
        const slim = (msgs || []).slice(-200).map((m: any) => {
          const c = m?.content
          let text = typeof c === "string" ? c : Array.isArray(c) ? c.map((p: any) => p?.text ?? "").join(" ") : (m?.text ?? "")
          if (!m?.role || !text) return null
          return { role: m.role, text: String(text).slice(0, 1500) }
        }).filter(Boolean)
        if (!slim.length) { inFlight.delete(sid); return }
        const safe = sid.replace(/[^A-Za-z0-9._-]/g, "_")
        const red = (x: string) => x
          .replace(/(cookie|authorization|token|bearer|apikey|api_key)\s*[:=]\s*(bearer\s+)?\S+/gi, "$1: <redacted>")
          .replace(/eyJ[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}/g, "<jwt>")
        const slimRed = slim.map((m: any) => ({ role: m.role, text: red(m.text) }))
        writeFileSync(`${stateDir}/turn_context.${safe}.json`, JSON.stringify({ session: sid, messages: slimRed }))
        const script = `${scriptsDir()}/turn_review.py`
        execFile("python3", [script, "--campaign", campaign, "--session", sid], { timeout: 150000 }, (err, stdout) => {
          inFlight.delete(sid)
          const note = String(stdout ?? "").trim()
          if (err) { log(`turn review failed ${sid}: ${String(err).slice(0, 120)}`); return }
          if (!note.startsWith("[ADVISOR TURN]")) return
          log(`turn note ${sid}: ${note.slice(0, 120)}`)
          const syn = (ctx.session as any).synthetic
          if (typeof syn === "function") {
            try {
              const r = syn({ sessionID: sid, text: note })
              if (r && typeof r.catch === "function") r.catch(() => {})
              try { unlinkSync(`${stateDir}/advisor_turn.latest`) } catch {}
            } catch { log(`synthetic failed ${sid}; prompt fallback will deliver`) }
          } else {
            log(`synthetic unavailable ${sid}; prompt fallback will deliver`)
          }
        })
      } catch (e) { inFlight.delete(sid); log(`turn review error ${sid}: ${String(e).slice(0, 120)}`) }
    }
    const ctrl = new AbortController()
    void (async () => {
      try {
        for await (const ev of ctx.event.subscribe({ signal: ctrl.signal, types: ["session.idle"] })) {
          const sid = String((ev as any)?.properties?.sessionID ?? (ev as any)?.sessionID ?? "")
          if (sid) void turnReview(sid)
        }
      } catch {}
    })()

    log("ready: live advisor feed on prompt + passive turn review on idle")
    return () => {
      void registration?.dispose?.()
    }
  },
})
