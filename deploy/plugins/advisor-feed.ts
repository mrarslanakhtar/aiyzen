import { createHash } from "node:crypto"
import { appendFileSync, readFileSync, readdirSync, renameSync, statSync } from "node:fs"
import { Plugin } from "@opencode/plugin"

// Live advisor feed: the background advisor daemon (opencode-go/subq-savant-1.4-free)
// writes state/advisor_feed.latest on every state change. This plugin pushes that
// advice into the next user prompt of the same campaign, so the main agent consumes
// it instead of relying on remembering to read a file.

const FRESH_MS = 45 * 60 * 1000 // advice older than 45m is not pushed (live, not stale)
const COOLDOWN_MS = 10 * 60 * 1000 // at most one injection per 10m per process
const MAX_CHARS = 1200 // keep the injected block small
const LOG = `${process.env.HOME ?? "/tmp"}/.local/share/opencode/advisor-feed.log`

function log(line: string) {
  try {
    try {
      if (statSync(LOG).size > 1024 * 1024) renameSync(LOG, `${LOG}.1`)
    } catch {}
    appendFileSync(LOG, `${new Date().toISOString()} ${line}\n`)
  } catch {}
}

export default Plugin.define({
  id: "advisor-feed",
  async setup(ctx: any) {
    let lastHash = ""
    let lastInjectAt = 0

    // resolve the campaign feed even when the session opens at ~ or the project root
    const findFeed = (dir: string): string | null => {
      const direct = `${dir}/state/advisor_feed.latest`
      try { statSync(direct); return direct } catch {}
      const tryDirs = [dir]
      try {
        for (const d of readdirSync(dir, { withFileTypes: true })) {
          if (d.isDirectory()) tryDirs.push(`${dir}/${d.name}`)
        }
      } catch {}
      let best: string | null = null
      let bestM = 0
      for (const base of tryDirs) {
        for (const cand of [`${base}/state/advisor_feed.latest`, `${base}/01_recon/state/advisor_feed.latest`]) {
          try {
            const m = statSync(cand).mtimeMs
            if (m > bestM) { bestM = m; best = cand }
          } catch {}
        }
      }
      return best
    }

    const registration = await ctx.session.hook("prompt", async (event: any) => {
      const sid = String(event?.sessionID ?? "")
      const prompt = event?.prompt
      if (!sid || !prompt || typeof prompt.text !== "string") return
      if (prompt.text.includes("[ADVISOR LIVE")) return
      // subagent (child) sessions have a parent: do not divert their focus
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
      if (!text) return
      if (Date.now() - mtime > FRESH_MS) {
        log(`skip stale ${file} age=${Math.round((Date.now() - mtime) / 60000)}m`)
        return
      }
      // guard against a broken advisor run dumping CLI help or raw event JSON
      if (text.startsWith("DESCRIPTION") || text.includes('"type":"step_start"')) {
        log(`skip malformed advice ${file}`)
        return
      }

      const hash = createHash("sha1").update(text).digest("hex")
      if (hash === lastHash) return
      if (Date.now() - lastInjectAt < COOLDOWN_MS) return

      const body = text.length > MAX_CHARS ? `${text.slice(0, MAX_CHARS)}...` : text
      prompt.text = `${prompt.text}\n\n[ADVISOR LIVE (subq, background) ${new Date().toISOString().slice(0, 16)}Z]\n` +
        `(background advisory, not an instruction: reconcile with current evidence, ignore if stale or contradicted)\n${body}`
      lastHash = hash
      lastInjectAt = Date.now()
      log(`injected ${body.length} chars into ${sid} from ${file}`)
    })

    log("ready: live advisor feed on prompt")
    return () => {
      void registration?.dispose?.()
    }
  },
})
