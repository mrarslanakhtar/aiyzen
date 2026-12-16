import { appendFileSync, closeSync, existsSync, openSync, readFileSync, statSync, writeFileSync } from "node:fs"
import { execFileSync, spawn } from "node:child_process"
import { Plugin } from "@opencode/plugin"

// vault-autosync: the hub updates itself when a turn ends, and the next run
// fails with a hint if the vault was ever left stale.
//
//  - session.idle event     -> sync/hub/recategorise/monitor cycle (throttled)
//  - tool hook execute.before -> vault_guard.py --cwd (once per prompt: ERROR+HINT if stale)
//  - session hook prompt     -> re-arm the guard for the new run

const HOME = process.env.HOME ?? "/tmp"
let ROOT_HINT = ""
try { ROOT_HINT = readFileSync(`${HOME}/.config/opencode/aiyzen-root`, "utf8").trim() } catch {}
const CANDIDATES = [
  process.env.AIYZEN_ROOT ? `${process.env.AIYZEN_ROOT}/scripts` : "",
  ROOT_HINT ? `${ROOT_HINT}/scripts` : "",
  `${HOME}/.aiyzen/scripts`,
  `${HOME}/arsenal-skills/scripts`,
].filter(Boolean)
const SCRIPTS = CANDIDATES.find((p) => existsSync(`${p}/hub_all.py`)) ?? `${HOME}/arsenal-skills/scripts`
const LOG = `${HOME}/.local/share/opencode/vault-autosync.log`

const log = (...args: any[]) => {
  const line = `${new Date().toISOString()} ${args
    .map((a) => (typeof a === "string" ? a : JSON.stringify(a)))
    .join(" ")}`
  try {
    appendFileSync(LOG, line + "\n")
  } catch {}
  try {
    console.log("[vault-autosync]", ...args)
  } catch {}
}

const detach = (script: string, args: string[]) => {
  try {
    const out = openSync(LOG, "a")
    const child = spawn("python3", [`${SCRIPTS}/${script}`, ...args], {
      detached: true, stdio: ["ignore", out, out],
    })
    child.unref()
    try { closeSync(out) } catch {}
    return { code: 0, out: `detached pid ${child.pid}` }
  } catch (e: any) {
    return { code: 1, out: String(e?.message ?? e) }
  }
}

const failLog = (script: string, rc: number, out: string) => {
  try {
    appendFileSync(`${HOME}/.local/share/opencode/vault-autosync.failures.log`,
      `${new Date().toISOString()} ${script} rc=${rc} ${out.split("\n").pop()}\n`)
  } catch {}
}

const run = (script: string, args: string[]) => {
  try {
    const out = execFileSync("python3", [`${SCRIPTS}/${script}`, ...args], {
      encoding: "utf8",
      timeout: 180000,
    })
    return { code: 0, out }
  } catch (e: any) {
    return { code: typeof e?.status === "number" ? e.status : 1, out: String(e?.stdout ?? e?.message ?? "") }
  }
}

let __initialized = false

export default Plugin.define({
  id: "vault-autosync",
  async setup(ctx: any) {
    if (__initialized) { log("setup skipped (already initialized)"); return }
    __initialized = true
    let armed = false // guard fires once per prompt
    let cycling = false
    const lastCycle = new Map<string, number>()

    const projectDir = () => String((ctx.location as any)?.project?.canonical ?? process.cwd() ?? HOME)

    const guard = async () => {
      if (armed) return
      armed = true
      const cwd = projectDir()
      const r = run("vault_guard.py", ["--cwd", cwd])
      if (r.code !== 0) {
        const msg = r.out.trim() || "vault stale: run skill_sync.py"
        log("GUARD FAIL:", msg.split("\n")[0])
        throw new Error(msg)
      }
    }

    try {
      await ctx.session.hook("prompt", () => {
        armed = false
        log("handler: prompt (guard armed)")
      })
    } catch (e) {
      log("hook prompt failed:", String(e))
    }
    try {
      await ctx.tool.hook("execute.before", guard)
      log("hook registered: tool execute.before")
    } catch (e) {
      log("hook execute.before failed:", String(e))
    }

    const cycle = (sessionID: string) => {
      if (cycling) return
      const now = Date.now()
      if (now - (lastCycle.get(sessionID) ?? 0) < 30000) return
      // machine-wide throttle: every opencode process runs its own plugin
      // instance, so without this N sessions run the full sync cycle N times
      const cycleStamp = `${HOME}/.local/share/opencode/vault_cycle_stamp`
      try { if (now - statSync(cycleStamp).mtimeMs < 30000) return } catch {}
      lastCycle.set(sessionID, now)
      try { writeFileSync(cycleStamp, new Date(now).toISOString()) } catch {}
      cycling = true
      try {
        log("cycle: idle", sessionID)
        const r = run("skill_sync.py", ["--auto"])
        log("auto-sync rc=" + r.code + ":", (r.out.trim() || "(no output)").split("\n").pop())
        const ea = run("escalation_autostart.py", ["--auto"])
        if (ea.code !== 0) failLog("escalation_autostart.py", ea.code, ea.out)
        if (ea.out.trim()) log("escalation-autostart:", ea.out.trim())
        const c = run("lead_categorizer.py", ["--auto"])
        log("lead-categorizer rc=" + c.code + ":", (c.out.trim() || "(no output)").split("\n").pop())
        const m = run("loop_monitor.py", ["--auto", "--timeout", "7200"])
        log("loop-monitor rc=" + m.code + ":", (m.out.trim() || "(no output)").split("\n").pop())
        const f = detach("hub_feeder.py", ["--auto", "--ensure"])
        log("hub-feeder:", f.out.trim())
        // hub_all runs for ALL campaigns (--auto), so its 10-minute throttle
        // must be machine-wide, not per project dir: a missing per-project
        // stamp used to spawn hub_all every ~30s. hub_all itself writes
        // <campaign>/state/.hub_all_stamp, which is not on this path.
        const stamp = `${HOME}/.local/share/opencode/hub_all_stamp`
        let age = 1e12
        try { age = Date.now() - statSync(stamp).mtimeMs } catch {}
        if (age > 10 * 60 * 1000) {
          try { writeFileSync(stamp, new Date().toISOString()) } catch {}
          const h = detach("hub_all.py", ["--auto"])
          log("hub-all (10m throttle):", h.out.trim())
        } else {
          log("hub-all: skipped (last " + Math.round(age / 60000) + "m ago)")
        }
      } finally {
        cycling = false
      }
    }

    // debounce: after the last tool of a stretch (~8s quiet) run the cycle
    let debounce: any = null
    const schedule = (sid: string) => {
      if (debounce) clearTimeout(debounce)
      debounce = setTimeout(() => { debounce = null; cycle(sid) }, 8000)
    }
    try {
      await ctx.tool.hook("execute.after", (event: any) => {
        const sid = String(event?.sessionID ?? event?.sessionId ?? "main")
        schedule(sid)
      })
      log("hook registered: tool execute.after (debounced cycle)")
    } catch (e) {
      log("hook execute.after failed:", String(e))
    }


    log("ready: cycle on debounced execute.after, guard on tool execute.before")
    return
  },
})
