import { createHash } from "node:crypto"
import { appendFileSync, readFileSync, statSync } from "node:fs"
import { Plugin } from "@opencode/plugin"

// Live advisor feed: the background advisor daemon (opencode-go/subq-savant-1.4-free)
// writes state/advisor_feed.latest on every state change. This plugin pushes that
// advice into the next user prompt of the same campaign, so the main agent consumes
// it instead of relying on remembering to read a file.

const FRESH_MS = 6 * 60 * 60 * 1000 // advice older than 6h is not pushed
const MAX_CHARS = 1200 // keep the injected block small
const LOG = `${process.env.HOME ?? "/tmp"}/.local/share/opencode/advisor-feed.log`

function log(line: string) {
  try {
    appendFileSync(LOG, `${new Date().toISOString()} ${line}\n`)
  } catch {}
}

export default Plugin.define({
  id: "advisor-feed",
  async setup(ctx: any) {
    const seen = new Map<string, string>()

    const registration = await ctx.session.hook("prompt", (event: any) => {
      const sid = String(event?.sessionID ?? "")
      const prompt = event?.prompt
      if (!sid || !prompt || typeof prompt.text !== "string") return
      if (prompt.text.includes("[ADVISOR LIVE")) return

      const dir = String(ctx.location?.directory ?? "")
      if (!dir) return
      const file = `${dir}/state/advisor_feed.latest`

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
      if (seen.get(sid) === hash) return

      const body = text.length > MAX_CHARS ? `${text.slice(0, MAX_CHARS)}...` : text
      prompt.text = `${prompt.text}\n\n[ADVISOR LIVE (subq, background) ${new Date().toISOString().slice(0, 16)}Z]\n${body}`
      seen.set(sid, hash)
      log(`injected ${body.length} chars into ${sid} from ${file}`)
    })

    log("ready: live advisor feed on prompt")
    return () => {
      void registration?.dispose?.()
    }
  },
})
