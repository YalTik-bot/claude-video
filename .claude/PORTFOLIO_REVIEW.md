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

1. Make sure all 6 repos are checked out (they already are in the session
   this review is bound to) and `git fetch` each to see what's new.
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
5. End with just the portfolio-level summary and a pointer to the report file.

### Why it's bound to a persistent session, not a fresh one per run

The scheduled task (`Portfolio Health Review`, weekly) is bound via
`persistent_session_id` to the session that set this up, because that
session already has all 6 repos cloned and push access to each one's
`claude/happy-ritchie-j5resx` branch. A `create_new_session_on_fire` trigger
spawns a bare session with none of that — no `add_repo`/`register_repo_root`
tools and no push credentials even for its own environment's repo — so a
first test run only reviewed `claude-video` and the report couldn't be
pushed. Keep this review bound to a session that already holds repo access;
don't switch it back to "fresh session per fire" without first giving that
fresh session a way to reach all 6 repos.
