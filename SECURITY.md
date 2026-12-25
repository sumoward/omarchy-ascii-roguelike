# Security Policy

Omarchy ASCII Roguelike is a local, single-player terminal game. It makes
no network connections during play and has no third-party Python dependencies.
The only game data it persists is the optional local Hall of Fame JSON file;
it contains scores, outcomes, and seeds, not saved games. Use `--no-save`
to play without writing scores.

## Supported versions

Only the latest release is supported.

## Reporting a vulnerability

If you find a security issue (for example, a way for crafted input or
environment variables to execute code or escape the terminal), please do
**not** open a public issue. Instead, report it privately to the maintainer
via GitHub (security advisories / private vulnerability reporting on the
repository, or a direct message to the maintainer).

Please include:

- a description of the issue and its impact,
- steps or a `--seed` / command line that reproduces it,
- your Python version and operating system.

You should get an acknowledgement within a week. Fixes will be released as
a new version with a note in `CHANGELOG.md`, crediting the reporter unless
they prefer to stay anonymous.
