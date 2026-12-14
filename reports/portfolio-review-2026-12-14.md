# Portfolio health review — 2026-12-14

This run (and the 2026-12-07 one, which queued while this conversation was
idle and is superseded by this one) found **no new commits in any of the 6
repos** since the 2026-12-04 review: every repo's `origin/claude/happy-ritchie-j5resx`
(or `origin/main`) is at the exact same commit it was on 2026-12-04, except
where this session itself pushed fixes afterward. No full 30-subagent
re-review was run this week — there is nothing new to find, and re-running
all 5 specialists against unchanged code would just repeat last week's
report. Checked with `git fetch` + `git log` against every repo; one stray
untracked debug file (`ARC_farmer/ctk_fout.txt`, leftover from last week's
test run, never committed) was deleted as housekeeping.

## What changed since 2026-12-04 (fixes applied in this conversation, not by new commits elsewhere)

- **onboarding-lock-bot** — the duplicated/drifted admin-check (5-6 places,
  `OVERRIDE_ALLOW_MANAGE_SERVER` only respected in one) is now unified into
  `admin.js`. The 7 `npm audit` advisories (1 critical, 3 high) are down to
  4 moderate (nested `glob`/`minimatch` inside `@sentry/bundler-plugins`,
  build-tooling only, no non-breaking fix yet).
- **Server1095-site** — `multer`/`body-parser` DoS advisories fixed via
  `npm audit fix` (verified: server boots, `/api/players` 200, no-auth
  POST still 403). Same 4 moderate `@sentry/bundler-plugins` advisories
  remain.
- **MGM-Server-1095** — `GET /auth/debug` now requires auth; it no longer
  leaks Discord client ID, redirect URI, guild/channel IDs, or DB
  health/error text to anonymous visitors.

## Still open (unchanged from 2026-12-04, not yet addressed)

- **ARC_farmer** — 3 of 51 tests were failing on `main` as of 2026-12-04
  (building-template detection for "vuur", score 0.735 vs 0.85 threshold).
  Not re-verified this run since nothing changed, but nothing has fixed it
  either — still worth a look.
- **LifeOS** — vendored `pdf.js` (3.11.174, ~2 years old) parses untrusted
  user-uploaded PDFs; `three.js` (r128, ~5 years old). Neither updated.
- Everything else flagged on 2026-12-04 (docs drift, under-tested paths,
  minor code duplication across all 6 repos) is unchanged — see
  `reports/portfolio-review-2026-12-04.md` for the full detail per repo.

## Portfolio summary

Quiet week — no new code anywhere, and the three items flagged as most
urgent last time (onboarding-lock-bot's admin-check bug, the two `npm
audit fix`-able repos, MGM's `/auth/debug` leak) are now fixed. The two
items still open (ARC_farmer's failing tests, LifeOS's stale PDF/3D
libraries) carry over to next week.
