# Security policy

## Supported versions

The latest **v0.3.5 development checkpoint** is the current testing target.
No version is yet a production-certified or actively supported commercial
release. Previous checkpoints are retained for reproducibility only.

## Reporting a vulnerability

Use GitHub's **Security → Report a vulnerability** private reporting feature
if it is enabled for this repository. Otherwise, contact the repository owner
via [their GitHub profile](https://github.com/rp0948566-hue) to arrange a
private channel. Do not disclose exploitable technical details, user data,
or credential material in a public issue. Private reporting must be enabled
by the maintainer in repository settings if not already enabled.

Please describe affected version, OS, reproducible steps using synthetic data,
impact, expected behavior, and any relevant redacted logs. We do not promise
a response SLA or bug-bounty reward at this development stage.

## Security boundaries and release requirements

- Bind local services to loopback only; do not expose through tunnels.
- Treat generated text and references as untrusted. A model cannot authorize
  execution, deletion, or transmission.
- Protect revision-bound review, session tokens, bounded inputs and queues.
- Verify pinned model/helper artifacts. Store signing keys outside Git.
- A compromised or privileged local host is outside the current guarantee.
- Require independent audit, native integration tests and production
  publisher signatures before public release.

See [release qualification](docs/RELEASE-QUALIFICATION.md) for unresolved gates.
