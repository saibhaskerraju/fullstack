# ADR-007: CodeQL for rules that need to understand the code

Date: 2026-12-27
Status: Accepted

## Context

Linters see one line or one file. Some rules need more: whether request input
reaches a shell command through other files, or whether a secret ends up in a log
under another name. CodeQL answers those, and lets us write our own rules.

## Decision

`task codeql` runs CodeQL in Docker with its `security-extended` rules and the
app's own in `codeql/`. Any finding fails it. `codeql/README.md` lists the rules.

It is not part of `task verify`: CodeQL's free licence covers open-source code
only, and `task verify` must also work in a private repo. The software factory's gate
runs it on public repos, on the folders a job changed. GitHub CI does not run it.

## Consequences

- Code that breaks a rule is changed; the rule is not. A person may narrow a rule
  that is wrong, with an example that proves it.
- Changes made outside the factory, or in a private repo, are not scanned unless a
  person runs `task codeql`; a private repo needs CodeQL's paid licence for that.
- A scan takes minutes and about 3 GB of memory, so it runs after the faster checks.
- The CodeQL version is fixed in `codeql/Dockerfile`. A new version can bring new
  findings, so it is updated in its own change.
