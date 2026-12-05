# Restricted HTTPS CONNECT proxy

This is the first server-side transport milestone for Proxi. It implements the
standard HTTP `CONNECT` method for HTTPS connections to explicitly approved
destinations.

## Scope

- Accepts authenticated HTTP CONNECT requests only.
- Permits destination port 443 only.
- Requires the requested DNS name to match `PROXI_ALLOWED_HOSTS`.
- Resolves the destination and rejects non-public IP addresses.
- Opens the upstream TCP connection to the vetted IP address.
- Relays the encrypted TLS byte stream without decrypting it.
- Does not forward ordinary HTTP requests yet.
- Does not implement SMTP, alternate-protocol tunneling, traffic obfuscation,
  or network-control evasion.

## Run locally

Requires Python 3.11 or newer. No third-party packages are required.

Set environment variables (see [.env.example](.env.example)); do not put real
credentials in that file or commit them. For example, in a shell:

```sh
export PROXI_BIND=127.0.0.1
export PROXI_PORT=8080
export PROXI_USERNAME='a-long-unique-user'
export PROXI_PASSWORD='use-a-long-random-secret'
export PROXI_ALLOWED_HOSTS='example.org'
python server/proxy_server.py
```

The server binds to localhost by default. Keep it that way for local testing.
If a remote client must connect, place the service behind an approved encrypted
transport or private network and configure firewall restrictions. Basic proxy
authentication sent over an unencrypted network is not safe.

## Browser configuration

Configure the browser's HTTP proxy host and port to the server address and
port. The current browser extension does not yet expose proxy credentials, so
authenticated browser integration is a follow-up task. Do not remove
authentication to work around that limitation.

## Current limitations

- HTTPS via CONNECT only; plain HTTP proxy requests return 405.
- DNS hostnames only; IP-literal destinations are rejected.
- Only port 443 is accepted.
- Host allowlisting is exact-zone plus subdomains.
- No per-user quotas, connection metrics, or automated integration tests yet.

This is an initial implementation and should be tested in a controlled
environment before any deployment. Use only destinations approved by the
network administrator.
