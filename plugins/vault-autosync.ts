import { appendFileSync, openSync } from "node:fs"
import { execFileSync, spawn } from "node:child_process"
import { Plugin } from "@opencode/plugin"

// vault-autosync: the hub updates itself when a skill ends, and the next skill
// run fails with a hint if the vault was ever left stale.
//
//  - stop hook            -> skill_sync.py --auto   (auto vault update at skill end)
//  - tool.execute.before  -> vault_guard.py --cwd   (once per prompt: ERROR+HINT if stale)
//  - prompt hook          -> re-arm the guard for the new skill run
//
// python + scripts are the source of truth; this plugin only triggers them.

const HOME = process.env.HOME ?? "/home/arslan"
import { existsSync } from "node:fs"
const CANDIDATES = [
  process.env.AIYZEN_ROOT ? `${process.env.AIYZEN_ROOT}/scripts` : "",
  `${HOME}/arsenal-skills/scripts`,
  `${HOME}/.aiyzen/scripts`,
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
    return { code: 0, out: `detached pid ${child.pid}` }
  } catch (e: any) {
    return { code: 1, out: String(e?.message ?? e) }
  }
}

const run = (script: string, args: string[]) => {
  try {
    const out = execFileSync("python3", [`${SCRIPTS}/${script}`, ...args], {
      encoding: "utf8",
      timeout: 120000,
    })
    return { code: 0, out }
  } catch (e: any) {
    return { code: typeof e?.status === "number" ? e.status : 1, out: String(e?.stdout ?? e?.message ?? "") }
  }
}

export default Plugin.define({
  id: "vault-autosync",
  async setup(ctx: any) {
    let armed = false // guard fires once per skill run

    const register = async (name: string, hook: any) => {
      try {
        await ctx.session.hook(name, hook)
        log("hook registered:", name)
      } catch (e) {
        log("hook registration failed:", name, String(e))
      }
    }

    // new skill run: re-arm the guard
    await register("prompt", () => {
      armed = false
      log("handler: prompt (guard armed)")
    })

    // start gate: first tool call of a run checks the vault; stale -> error + hint
    await register("tool.execute.before", (event: any) => {
      if (armed) return
      armed = true
      log("handler: tool.execute.before (guard firing)")
      const cwd = process.cwd() || HOME
      const r = run("vault_guard.py", ["--cwd", cwd])
      if (r.code !== 0) {
        const msg = r.out.trim() || "vault stale: run skill_sync.py"
        log("GUARD FAIL:", msg.split("\n")[0])
        throw new Error(msg)
      }
    })

    // skill end: update the hub automatically (no reminder needed) + round counter + 5-round leads loop
    await register("stop", () => {
      log("handler: stop (cycling)")
      const r = run("skill_sync.py", ["--auto"])
      log("auto-sync rc=" + r.code + ":", (r.out.trim() || "(no output)").split("\n").pop())
      const b = run("hub_leads.py", ["--round-bump"])
      if (b.out.trim()) log("round:", b.out.trim())
      // every 5 rounds -> synchronize ALL hub backends + recategorise leads
      const h = detach("hub_all.py", ["--auto"])
      log("hub-all:", h.out.trim())
      const c = run("lead_categorizer.py", ["--auto"])
      if (c.out.trim()) log("lead-categorizer:", c.out.trim().split("\n").pop())
      // monitor anomalies every cycle (fast)
      const m = run("loop_monitor.py", ["--auto", "--timeout", "7200"])
      log("loop-monitor rc=" + m.code + ":", (m.out.trim() || "(no output)").split("\n").pop())
      log("handler: stop done")
    })

    // safety net: also sync on idle if the stop hook did not fire
    const controller = new AbortController()
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          const type = String((event as any)?.type ?? "")
          if (type === "session.idle") {
            const r = run("skill_sync.py", ["--auto"])
            if (r.out.trim()) log("idle-sync:", r.out.trim())
          }
        }
      } catch (e) {
        if (!controller.signal.aborted) log("event stream error:", String(e))
      }
    })()

    log("ready: auto vault sync on stop/idle, guard on first tool of each run")
    return () => controller.abort()
  },
})
