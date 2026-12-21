# Portfolio health review — 2026-12-21

**No new commits in any of the 6 repos** since the 2026-12-14 review. Every
repo's `origin/claude/happy-ritchie-j5resx` (or `origin/main`) is at the
exact same commit it was last week:

| Repo | Commit |
|---|---|
| onboarding-lock-bot | `098a94e` |
| Server1095-site | `f0cd2de` |
| MGM-Server-1095 | `08f343e` |
| LifeOS | `2778590` |
| ARC_farmer | `8e7283d` |
| claude-video | `4d7ba46` |

Checked with `git status -s` (nothing uncommitted) + `git fetch origin` +
`git log` against each repo. No full 30-subagent re-review was run — there
is nothing new to find, and re-running all 5 specialists against unchanged
code would just repeat the 2026-12-04 report.

## Still open (unchanged from 2026-12-14, not yet addressed)

- **ARC_farmer** — 3 of 51 tests were still failing as of the last check
  (building-template detection for "vuur", score 0.735 vs 0.85 threshold,
  across 3 fixtures). Also a stale assertion in `tests/test_instellingen.py`
  (expects 5 status keys, code has had 6 since `c6e2c1c`, missing `beloning`).
- **LifeOS** — vendored `pdf.js` (3.11.174, ~2 years old, parses untrusted
  user-uploaded PDFs) and `three.js` (r128, ~5 years old) are still not
  updated. Possible SSRF via the `ics-proxy` Supabase edge function also
  still unverified (code not in this repo).
- Everything else flagged on 2026-12-04 (docs drift, under-tested paths,
  minor code duplication) is unchanged — see
  `reports/portfolio-review-2026-12-04.md` for full detail per repo.

## Portfolio summary

Second quiet week in a row — no new code anywhere since the admin-check
and dependency fixes went in on 2026-12-14. Nothing urgent (no new secret,
no new broken build, no new security hole). The two carried-over items
(ARC_farmer's 3 failing tests, LifeOS's stale pdf.js/three.js) are routine
upkeep, not urgent, and remain open for whenever there's appetite to pick
them up.
