# Security and acceptable use

Proxi is intended only for networks and proxy services that the user is authorized to access.

## Requirements

- Do not use the project to evade an organization’s network controls or access restrictions.
- Do not disguise proxy traffic as SMTP, email, DNS, or another unrelated protocol.
- Do not disable TLS certificate validation.
- Do not collect credentials, browsing history, or page contents unless strictly required by an explicitly approved feature and clearly disclosed.
- Keep secrets out of source control and logs.
- Make network-setting changes visible and reversible.

If a deployment is managed by an organization, obtain approval from its network administrator before configuring or using a proxy.
