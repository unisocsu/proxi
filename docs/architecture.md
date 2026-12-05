# Architecture

## Initial shape

The project is separated into three layers:

1. **Browser UI** — configuration screen, validation, and visible connection status.
2. **Configuration layer** — stores only the approved proxy endpoint and non-secret preferences.
3. **Authorized proxy service** — an independently operated service provided or approved by the network administrator.

The browser UI must not silently change network settings. Enabling, changing, or disabling a proxy must be an explicit user action, with a clear indication of the active configuration.

## Transport

The project will use documented, supported interfaces for an authorized proxy service. It will not disguise proxy traffic as email, SMTP, or another unrelated protocol, and it will not attempt to bypass network filtering or access controls.

## HTTP and HTTPS

The intended application protocol scope is HTTP and HTTPS. HTTPS connections must preserve normal TLS certificate validation; the client must not intercept, weaken, or replace certificate checks.

## Browser compatibility

Keep the UI small and progressively enhanced. Do not assume modern extension APIs are available on every target browser. Browser support will be documented per release after the target versions are selected.

## Not in the first milestone

- A custom network tunnel or transport protocol.
- SMTP transport or email-based relaying.
- Remote browsing or video streaming.
- Authentication bypass, stealth, or filter evasion.
