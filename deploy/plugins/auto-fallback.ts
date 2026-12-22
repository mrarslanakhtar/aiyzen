import { appendFileSync } from "node:fs"
import { Plugin } from "@opencode/plugin"

type Ref = { providerID: string; id: string }

const GENERAL: Ref[] = [
  { providerID: "opencode", id: "big-pickle" },
  { providerID: "opencode", id: "deepseek-v4.1-flash-free" },
  { providerID: "opencode", id: "flint-v1.1-free" },
  { providerID: "opencode", id: "hy4-flash-free" },
  { providerID: "opencode", id: "iceman-free" },
  { providerID: "opencode", id: "mimo-v2.6-flash-free" },
  { providerID: "opencode", id: "muse-ember-1.1-free" },
  { providerID: "opencode", id: "nemotron-3.5-lightning-free" },
  { providerID: "opencode", id: "nemotron-3.5-super-vl-free" },
  { providerID: "opencode", id: "subq-savant-1.4-free" },
  { providerID: "opencode-go", id: "subq-savant-1.4-free" },
  { providerID: "crowllm", id: "nemotron-3-ultra-550b-a55b:free" },
  { providerID: "crowllm", id: "nemotron-3.5-lightning-30b-a3b:free" },
]

const UNCENSORED: Ref[] = [
  { providerID: "refuseless", id: "qwen4-35b-abliterated" },
  { providerID: "crowllm", id: "nemotron-3-ultra-550b-a55b-uncensored:free" },
  { providerID: "crowllm", id: "k2-horizon-375b-a23b-uncensored:free" },
  { providerID: "crowllm", id: "gemma-4-31b-uncensored:free" },
  { providerID: "crowllm", id: "particle-1-uncensored:free" },
  { providerID: "crowllm", id: "nemotron-3.5-lightning-30b-a3b-uncensored:free" },
  { providerID: "refuseless", id: "deepseek-v4.1-flash-abliterated-fast" },
  { providerID: "refuseless", id: "deepseek-v4.1-flash-abliterated" },
  { providerID: "refuseless", id: "glm-5.3-abliterated" },
]

const MAX_ATTEMPTS = 8
const DELAY_MS = 500

const keyOf = (model: Ref) => `${model.providerID}/${model.id}`

const isUncensored = (model: Ref) =>
  /uncensored|abliterated/i.test(model.id) || model.providerID === "refuseless" || model.providerID === "malibu"

const chainFor = (model: Ref) => (isUncensored(model) ? UNCENSORED : GENERAL)

const nextFor = (model: Ref): Ref | undefined => {
  const chain = chainFor(model)
  const index = chain.findIndex((item) => item.providerID === model.providerID && item.id === model.id)
  if (index >= 0) return chain[index + 1]
  return chain[0]
}

export default Plugin.define({
  id: "auto-fallback",
  async setup(ctx: any) {
    // The advisor forces its model: a fallback would silently change which model answered.
    if (process.env.AIYZEN_NO_FALLBACK || process.env.ADVISOR_NO_FALLBACK) {
      console.log("[auto-fallback] disabled by AIYZEN_NO_FALLBACK")
      return
    }
    type Entry = {
      attempts: number
      next?: Ref
      primary?: Ref
      lastError?: string
    }

    const state = new Map<string, Entry>()
    const logFile = `${process.env.HOME ?? "/tmp"}/.local/share/opencode/auto-fallback.log`
    const log = (...args: any[]) => {
      const line = `${new Date().toISOString()} ${args
        .map((arg) => (typeof arg === "string" ? arg : JSON.stringify(arg)))
        .join(" ")}`
      try {
        appendFileSync(logFile, line + "\n")
      } catch {}
      console.log("[auto-fallback]", ...args)
    }

    const entryFor = (sessionID: string): Entry => {
      let entry = state.get(sessionID)
      if (!entry) {
        entry = { attempts: 0 }
        state.set(sessionID, entry)
      }
      return entry
    }

    const register = async (name: string, hook: any) => {
      try {
        await ctx.session.hook(name, hook)
        log("hook registered:", name)
      } catch (error) {
        log("hook registration failed:", name, String(error))
      }
    }

    await register("retry", async (event: any) => {
      const status = event?.error?.status
      const message = String(event?.error?.message ?? "")
      const retryable =
        status === 429 ||
        status === 401 ||
        status === 403 ||
        status === 502 ||
        status === 503 ||
        /rate.?limit|too many requests|lane is busy|overloaded|insufficient_quota|freeusage|capacity|temporarily busy|invalid api key|forbidden|not available in your country|trains on request data|billed from your balance|balance is empty|model is not available|model .* isn't available/i.test(
          message,
        )
      if (!retryable) return
      // A model probe must see the real model answer, never a fallback model.
      if (process.env.AIYZEN_NO_FALLBACK === "1" || process.env.OPENCODE_NO_FALLBACK === "1") return

      const sessionID = String(event.sessionID)
      const entry = entryFor(sessionID)

      // Ignore auxiliary requests (titles, summaries) when we know the primary model.
      if (entry.primary && keyOf(entry.primary) !== keyOf(event.model)) return

      entry.attempts += 1
      entry.lastError = message.slice(0, 160)

      if (entry.attempts > MAX_ATTEMPTS) {
        event.decision = { retry: false }
        log("giving up after", entry.attempts, "attempts on", keyOf(event.model), "-", entry.lastError)
        return
      }

      const next = nextFor(event.model)
      if (!next || keyOf(next) === keyOf(event.model)) {
        log("no next model for", keyOf(event.model))
        return
      }

      entry.next = next
      log("retryable error on", keyOf(event.model), "->", keyOf(next))

      if (next.providerID !== event.model.providerID) {
        try {
          await ctx.session.switchModel({ sessionID, model: next })
          log("session model switched to", keyOf(next))
        } catch (error) {
          log("switchModel failed:", String(error))
        }
      }

      event.decision = { retry: true, delay: DELAY_MS }
    })

    await register("experimental.model.resolve", (event: any) => {
      if (event.kind === "primary") {
        entryFor(String(event.sessionID)).primary = {
          providerID: event.model.providerID,
          id: event.model.id,
        }
      }
      if (event.kind === "title") return

      const entry = state.get(String(event.sessionID))
      if (!entry?.next) return
      // The resolve hook only accepts a model from the same provider.
      if (entry.next.providerID !== event.model.providerID) return
      if (entry.next.id === event.model.id) return

      event.model = { providerID: event.model.providerID, id: entry.next.id }
      log("resolved request to", keyOf(entry.next))
    })

    // Each new user prompt starts a fresh escalation chain.
    await register("prompt", (event: any) => {
      const sessionID = event?.sessionID
      if (sessionID) {
        state.delete(String(sessionID))
        log("reset for new prompt", String(sessionID))
      }
    })

    const controller = new AbortController()
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          const type = String((event as any)?.type ?? "")
          if (type === "session.idle") {
            const sessionID = (event as any)?.properties?.sessionID ?? (event as any)?.sessionID
            if (sessionID) state.delete(String(sessionID))
          }
        }
      } catch (error) {
        if (!controller.signal.aborted) log("event stream error:", String(error))
      }
    })()

    log("ready with", GENERAL.length, "general and", UNCENSORED.length, "uncensored fallbacks")
    return () => controller.abort()
  },
})
