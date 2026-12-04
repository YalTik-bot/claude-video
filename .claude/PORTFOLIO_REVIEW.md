# Portfolio review — main agent + 5 specialists

This describes the "hoofdagent + 5 agents" setup that follows up on and improves
the user's projects:

- `yaltik-bot/onboarding-lock-bot`
- `yaltik-bot/server1095-site`
- `yaltik-bot/mgm-server-1095`
- `yaltik-bot/lifeos`
- `yaltik-bot/arc_farmer`
- `yaltik-bot/claude-video`

## The 5 specialists (`.claude/agents/`)

| Agent | Specialty |
|---|---|
| `security-auditor` | secrets, auth, injection, SSRF, dependency CVEs, PII handling |
| `code-quality-reviewer` | duplication, dead code, structure, naming, simplification |
| `test-ci-engineer` | test coverage/quality, CI config health, build/release scripts actually run |
| `dependency-release-manager` | outdated/unused dependencies, version-sync across files, release hygiene |
| `docs-maintainer` | docs vs. actual code drift, broken install/setup instructions |

Each is a normal Claude Code subagent definition (model: inherit) with its own
system prompt, tool access, and output format. They can be invoked directly
any time — "use the security-auditor on this repo" — not only during the
scheduled review.

## The main agent (orchestrator)

There is no separate subagent file for the orchestrator: it's whichever
top-level session is running the review (interactively, or the weekly
scheduled task). Its job, each run:

1. For each of the 6 repos: attach it (`add_repo` + `register_repo_root` if not
   already present in this session), on its default branch.
2. For each repo, dispatch all 5 specialists (via the `Agent` tool,
   `subagent_type` set to the agent's name) against that repo's current state.
   Run independent dispatches in parallel where possible.
3. Collect each specialist's report, drop duplicate/low-value noise, and
   produce one prioritized summary per repo (Critical/High first) plus a
   one-paragraph portfolio-level summary (what's most worth doing this week
   across all 6 projects).
4. Write the full report to `reports/portfolio-review-<date>.md` in this
   repo (`claude-video`) on its `claude/happy-ritchie-j5resx` branch, commit,
   and push.
5. End the session's final message with the portfolio-level summary and a
   pointer to the report file, so it surfaces in the push notification.

This file is documentation, not code the main agent has to read at runtime —
the scheduled task's own prompt restates these steps so a fresh session can
run them standalone.
