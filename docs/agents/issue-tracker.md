# Issue tracker: GitHub

Issues and specs for this repository live as GitHub issues. Use the `gh` CLI from inside the clone; it infers the repository from the remote. Run `gh issue --help` for command syntax.

## Repository conventions

- Issue labels come from `docs/agents/triage-labels.json`; the Markdown table in `docs/agents/triage-labels.md` mirrors it. Every triaged issue gets exactly one category label and one state label.
- Pull requests as a request surface: **no**. External PRs are not treated as feature requests.
- A bare `#42` can be an issue or a PR (GitHub shares one number space): try `gh pr view 42`, then `gh issue view 42`.
- When a skill says "publish to the issue tracker", create a GitHub issue. When it says "fetch the relevant ticket", run `gh issue view <number> --comments`.
