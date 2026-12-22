# Security Policy — baysoz-logcorr

**Maintainer:** Baysöz Labs <baysozlabs@proton.me>

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | yes |

## Security model

`baysoz-logcorr` is an offline, local CLI/library. It:
- reads local JSON files specified by the user,
- performs deterministic in-memory analysis,
- writes reports to stdout or a user-specified local file.

It does **not** make network calls, execute embedded code, load plugins, or invoke shells.

## Threat considerations

- **Malicious input**: JSON payloads are untrusted. Parsing uses `json.loads` (no code execution). Loader validates expected types and fails with a controlled error on malformed top-level shapes.
- **Path handling**: file paths are used as provided by the operator; no implicit traversal or remote fetch.
- **Output injection**: reports are data (text/JSON/SARIF). No HTML rendering.
- **Secrets**: the tool does not require credentials and does not emit secrets. Do not feed files containing secrets into CI logs unnecessarily.
- **Dependencies**: runtime has zero third-party dependencies (stdlib only), minimizing supply-chain surface.

## Reporting a vulnerability

Report security issues privately to **Baysöz Labs** at <baysozlabs@proton.me>.
Include: affected version, reproduction input, impact, and suggested fix if available.
We will acknowledge reports and coordinate a fix/release.

## Hardening notes

- Run in CI with least-privilege workflow permissions (`contents: read`).
- Pin CI action versions in your own workflows as policy requires.
- Use `--fail-on error` (default) for merge gates; use `--fail-on warning` for stricter posture.
