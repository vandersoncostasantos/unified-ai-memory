# Security Policy

## Reporting a Vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Report security issues privately via **GitHub Private Vulnerability Reporting** under the **Security** tab of this repository, or by emailing `vcsantos@gmail.com`.

## Security Considerations for Users

- Because AI coding-agent transcripts can contain proprietary source code or secrets, always bind your local Qdrant instance to loopback (`127.0.0.1:6333`) unless Qdrant authentication and TLS are explicitly configured.
- Never expose an unauthenticated Qdrant instance on `0.0.0.0`.
