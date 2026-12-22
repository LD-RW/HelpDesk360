# 0005 — Deliver the handbook alongside the workspace

Accepted · 2026-12-22 UTC

## Context and drivers

New users need platform-specific setup instructions before login. Reviewers also need the engineering documentation for the exact version they are testing. The launch process must stay simple on Windows and Linux.

## Options and decision

GitHub-only Markdown costs little to maintain but lacks integrated navigation and local search. A separate hosted site enables independent releases but can drift from the app and requires another deployment. Build the Markdown with MkDocs Material in a separate image stage and serve the output from NGINX under /docs/. Use the same source for developer previews. Keep search, diagrams and styles local to the pilot.

## Consequences

Documentation is available before authentication. Include only public project information and fictional examples. Keep the handbook's script policy scoped to its static path. The gateway build needs Node and Python build stages, and a broken link can block the build. Keep dependencies pinned and validate the strict build in CI. Local browser access needs no new port or runtime service.
