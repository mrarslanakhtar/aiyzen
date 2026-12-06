# Module: Mobile

Load for Android and iOS apps, their APIs, deep links, WebViews, and local storage.

---

## Classes and what pays

| Class | Root cause to prove | Executed proof |
|---|---|---|
| Insecure storage | Token or PII in plaintext prefs, files, or keychain misuse | File read from a second process or backup |
| Missing pinning | TLS interception possible | Proxied traffic in cleartext |
| Deep link hijack | Unvalidated scheme or host routes to a privileged screen | Attacker link opens authenticated state |
| Exported component | Activity/service/provider exported without permission | External intent performs the action |
| WebView bridge | `addJavascriptInterface` exposes native methods | JS calls a native method with attacker input |
| API authz | Mobile endpoint trusts client-side checks | Second account reads or writes |
| Hardcoded secret | Key or token in APK/IPA | Extracted and used |
| Intent injection | Untrusted extras reach a privileged sink | Redirect or action performed |
| Backup exposure | `allowBackup` with sensitive data | Data extracted from backup |
| Deep-link OAuth | `redirect_uri` accepts custom scheme | Code or token intercepted |

---

## Impact vocabulary

token theft; account takeover; local data exposure (state the fields); unauthorized action; code execution via bridge; location or contact disclosure; payment manipulation.

Quantify: how many records, which fields, whether device access is required.

---

## Proof bar

| Claim | Minimum proof |
|---|---|
| Storage | `adb` pull or file read with the exact path and contents |
| Pinning absent | Proxy log showing the request |
| Deep link | `adb shell am start` with the link and the resulting screen |
| Exported component | `am start` or `am broadcast` from outside the app |
| Bridge | JS snippet and native log line |
| Secret | Extracted value and a successful API call |
| API authz | Two accounts, response diff |

Show the control: the same action fails when the component is not exported, or when the token is absent.

---

## Severity anchors

- Server-side impact vs client-only.
- Device access required (lost device, malicious app, physical).
- Token scope and lifetime.
- PII sensitivity.
- Whether the app version is current.
- Whether the same API is reachable from web.

---

## Typical conditionals

- Android version or OEM behavior.
- App in foreground vs background.
- Rooted or jailbroken device.
- Custom scheme registered by another app.
- Feature flag in the app config.
- Biometric or PIN gate.

---

## Common triager rebuttals

| Rebuttal | Answer |
|---|---|
| "Requires a rooted device" | Show the same path on a stock device, or scope the impact |
| "Client-side only" | Show the server trusts the client value |
| "No server impact" | Quantify the local data and the token it exposes |
| "Intended deep link" | Show it reaches a privileged screen without auth |
| "Duplicate of the API bug" | Root cause: client routing vs server authorization |

---

## Title nouns

deep link, exported activity, WebView bridge, keystore, shared preferences, backup, intent extra, redirect scheme, pinning, app bundle.

---

## Pitfalls

- Reporting a missing pinning flag without showing the intercepted traffic.
- Treating a debuggable build as production.
- Ignoring that the API is also reachable from the web, which changes the asset.
- Claiming local storage exposure without stating who can read it.
- Forgetting that iOS keychain accessibility is a separate control from Android keystore.
