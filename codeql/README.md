# CodeQL

`task codeql` scans the app with CodeQL in Docker and fails when it finds
anything. Each finding is one line, `path:line:column: rule: message`.

**Public repos only.** CodeQL is free for open-source code. Its licence does not
allow scanning a private repo without paying, on your own computer either.

## Who runs it

- **The software factory's gate**, once every other check passes, on each folder the
  job changed:
  `docker compose -f compose.codeql.yml run --rm --build codeql backend`
- **You**, with `task codeql`, or `task codeql -- backend` for one folder. Do this for
  code written outside the factory: GitHub CI does not scan.

It exits with 0 when the code is clean, 1 when it found something, and 2 when CodeQL
itself failed.

## Rules

CodeQL's own security rules run first (its `security-extended` suites): command, SQL
and log injection, unsafe file paths, cross-site scripting and more. This app adds:

<!-- >>> layer:api -->
| Backend rule | What it stops |
|---|---|
| `HttpxOnly` | an HTTP client other than `httpx` |
| `CentralizedEnvAccess` | reading the environment outside `app/settings.py` |
| `WeakJwtVerification` | `jwt.decode` without algorithms or audience, or with a check turned off |
| `SensitiveDataLogging` | passwords, tokens, keys and personal numbers in a log, also through other variables |
| `PromptLogging` | AI prompts, messages and embeddings in a log |
<!-- <<< layer:api -->
<!-- >>> layer:web -->

| Frontend rule | What it stops |
|---|---|
| `HomeMadeControl` | plain or disguised buttons, inputs, selects, tables and dialogs, clickable `div`s and home-made side panels |
| `OtherUiLibrary` | a UI library other than the shadcn/ui components in `components/ui` |
<!-- <<< layer:web -->

The rules know patterns, not intent: a panel built in an unusual way can pass.
Reviewers still read the code.

## Files

| Path | Holds |
|---|---|
| `Dockerfile`, `../compose.codeql.yml` | CodeQL at a fixed version; the repo is read-only and there is no network |
| `scan.py` | runs the scan and prints the findings |
| `config.yml` | the folders that are not scanned, such as tests |
| `*-policy/queries/` | the rules |
| `*-tests/` | good and bad examples of every rule (`task codeql:test`) |
| `results/` | the full reports, not committed; open them with the SARIF Viewer in VS Code |

## Running it

The first run downloads about 700 MB. A scan of the empty template takes about two
minutes and CodeQL is told to use 3 GB of memory: set `CODEQL_RAM_MB` to change it.

## Changing a rule

Only a person changes a rule. Edit the query, add an example to its folder in
`*-tests/`, and run `task codeql:test`. When the new result is right, copy the
"actual" lines it prints into the `.expected` file.

If a finding is wrong, narrow the rule and add the code to its good example. There
is no comment that hides a single finding.
