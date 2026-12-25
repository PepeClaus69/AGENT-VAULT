# Security Policy

AGENT-VAULT treats every package as untrusted data. Version 0.1.0 does not execute skill instructions or grant declared capabilities.

## Reporting

Do not publish exploit details before maintainers have had a reasonable opportunity to investigate. Open a private security advisory through GitHub's **Security** tab where available, or contact the repository maintainers through GitHub.

Include affected version, operating system, reproduction steps, expected and actual behavior, and impact. Do not include credentials, tokens, private keys, wallet seeds, or personal data.

## Scope

In scope: archive traversal, link/special-file handling, integrity bypass, unsafe writes, parser failures, dependency confusion within local resolution, and unintended code execution.

Out of scope: claims that skill text is safe, trustworthy, accurate, or resistant to prompt injection. Hashes verify bytes only; they do not authenticate publishers.
