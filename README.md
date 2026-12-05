# Proxi

Proxi is a browser-side project for working with an **explicitly authorized HTTP/HTTPS proxy**.

## Project scope

The initial repository establishes the project structure and security requirements before implementing network behavior.

- Browser extension as the initial user interface.
- Support only for a proxy endpoint that the user or network administrator is authorized to use.
- Clear connection state and configuration validation.
- No SMTP-based tunneling, covert transport, or mechanisms intended to evade network access controls.
- No collection or forwarding of browsing data beyond what is necessary for an approved proxy configuration.

## Current status

This is an initial documentation scaffold. No proxy traffic is routed yet.

See:
- [Architecture](docs/architecture.md)
- [Roadmap](docs/roadmap.md)
- [Security model](SECURITY.md)

## Development

The implementation language and extension target will be selected after the supported browser versions and approved proxy interface are confirmed.
