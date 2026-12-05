# Proxi Chromium extension

This is an early UI/configuration prototype. It configures Chromium to use an HTTP proxy endpoint that you are authorized to access. It does not include or deploy a proxy server.

## Load locally

1. Open `chrome://extensions` in Chromium or Chrome.
2. Enable **Developer mode**.
3. Select **Load unpacked**.
4. Choose this repository's `extension/` directory.
5. Open the Proxi toolbar button and enter the hostname and port supplied by your authorized proxy administrator.

## Important behavior

- Enabling the extension changes the proxy setting for the regular browser profile.
- Disabling it clears the extension's proxy override.
- The proxy endpoint must already exist and support the traffic you intend to use.
- HTTPS relies on the proxy's normal CONNECT support and the browser's normal TLS certificate validation.
- This prototype does not implement authentication, PAC files, proxy discovery, or a proxy server.
- Do not put passwords or tokens in the host field.

## Compatibility

The first prototype targets Chromium Manifest V3. Firefox support and older browser support have not yet been implemented or tested.
