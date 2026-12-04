# Portfolio health review — 2026-12-04

Run by the main orchestrator agent, dispatching 5 specialist subagents
(security-auditor, code-quality-reviewer, test-ci-engineer,
dependency-release-manager, docs-maintainer) against each of the 6 repos.
This was the first run — there is no previous review to diff against.

## Portfolio summary

Nothing catastrophic across any of the 6 repos — no exposed real credentials,
no RCE, no unauthenticated write access to someone else's data. The most
worth doing this week, in rough priority order:

1. **onboarding-lock-bot** — the "is this user an admin" check is
   independently reimplemented in 5 places and has already drifted: turning
   off `OVERRIDE_ALLOW_MANAGE_SERVER` only restricts one of the five checks,
   not all of them. This is a real security-adjacent correctness bug, not
   just a style issue.
2. **Server1095-site** and **onboarding-lock-bot** both have `npm audit`
   fixable vulnerabilities (multer + body-parser DoS on Server1095-site;
   7 advisories including 1 critical on onboarding-lock-bot) — `npm audit
   fix` resolves these with no breaking changes on both.
3. **MGM-Server-1095** — `GET /auth/debug` has no auth check and leaks
   Discord client ID, redirect URI, guild/channel IDs, and live DB
   health/error text to anyone. Quick fix: add `requireAuth`.
4. **ARC_farmer** — 3 of 51 tests are *currently failing on `main`*
   (building-template detection for "vuur", score 0.735 vs the 0.85
   threshold) — this predates this session and is a real, live regression
   in the bot's building detection, not something this review caused.
5. **LifeOS** vendors a ~2-year-old `pdf.js` (3.11.174) that parses
   untrusted user-uploaded PDFs, and a ~5-year-old `three.js` (r128) —
   worth checking pdf.js's security advisories before more users upload
   files.

Everything else below is routine upkeep: documentation drift, missing env-var
docs, duplicated logic that's starting to bit-rot, and under-tested code
paths. None of it is time-critical.

---

## onboarding-lock-bot

**Priority 1 (High) — admin-check logic duplicated 5x, already out of sync.**
`groups.js:isManager`, `index.js:isOverrideUser` + `canManage`,
`dashboard/server.js:isManager`, `events.js:alertAdmins`,
`birthdays.js:notifyAdmins` each reimplement "is this user an admin"
independently. `index.js`'s `isOverrideUser` respects
`OVERRIDE_ALLOW_MANAGE_SERVER=false`; the other four don't. Toggling that
env var only narrows one of five admin checks. **Fix:** extract
`getAdminIds()` + `isAdminOrManager()` into one shared helper, use it
everywhere.

**Priority 2 (High) — `npm audit`: 6 vulnerabilities (3 high, 3 moderate),
all non-breaking fixes available** via `undici`/`ws` (discord.js),
`qs` (express), `minimatch` (sentry tooling). Run `npm audit fix` and
commit the updated lockfile.

**Priority 3 (Medium) — no tests exist at all.** CI only runs ESLint +
`node --check` on 3 of 8 source files; the persistence layer
(`storage.js`), date parsing, waitlist-promotion state machine, and
birthday-scheduling logic all have zero coverage. `groups.js` already
exports a `_test` hook that nothing consumes — scaffolding for tests that
were never written.

**Priority 4 (Low) — PII committed to git**: `seeds/origin-seeds.json` has
real Discord user IDs + names + home country, not gitignored (unlike the
runtime data files). Move to `DATA_DIR` or gitignore it.

**Docs drift (Low):** README's override-permission description understates
who can bypass the lock (omits the `ManageGuild` default); audit-log
detection window is actually 15s, README says 10s; the dashboard API list
in README is missing most real endpoints (birthdays, groups, undo/trash,
calendar).

---

## Server1095-site

**Priority 1 (High) — `multer@2.4.0`**: confirmed DoS advisory
(GHSA-q7qp-rjg7-q26m), reachable via the admin-gated OCR upload endpoint.
**body-parser** (transitive via express): DoS advisory, reachable by
**unauthenticated** requests to any POST/PUT route. Both fixed by
`npm audit fix` (non-breaking).

**Priority 2 (Medium) — rate limiting trusts an unvalidated
`X-Forwarded-For`** with no `app.set('trust proxy', ...)` configured —
plausibly bypassable, defeating the OCR rate limit and poisoning visit
analytics. Fix: set `trust proxy` correctly for Railway and use `req.ip`.

**Priority 3 (Low) — admin token sent via `?key=` query string** in one
call site (`toggleNocount`) instead of the header the rest of the app uses
— query-string tokens can leak into logs/history.

**Priority 4 (Low) — no automated tests beyond a smoke test.** The
highest-risk untested code is the bulk-upsert merge logic and the OCR
undo/rollback path (data-loss risk if it regresses).

**Docs drift (Low):** README's seed-bootstrap player count is stale (says
172, actually 192); the whole Origins/Alliances feature (and its env vars)
is undocumented; the new `scripts/make_banner.js` entry point is
undocumented.

**Code quality (Low):** the "consensus median by name" OCR-dedupe logic is
copy-pasted 4x in `server.js` and has already drifted slightly between
copies.

---

## MGM-Server-1095

**Priority 1 (Medium-High) — `GET /auth/debug` has no auth check**, unlike
every other route. Leaks `DISCORD_CLIENT_ID`, exact redirect URI, guild ID,
channel ID, live DB health, and driver error text to any anonymous visitor.
**Fix:** add `requireAuth` or remove it before shipping.

**Priority 2 (Medium) — Node engine floor is `>=18`**; Node 18 reached
end-of-life 2025-04-30 and no longer receives security fixes. CI already
runs Node 20 — bump the `engines` field to match.

**Priority 3 (Medium) — any authenticated guild member (not just admins)
can create/retitle events** via `POST /api/events` — `requireAuth` doesn't
check `ManageGuild`. Comments suggest this is intentional ("everyone can,
as requested") but it's inconsistent with the Discord-side `/mgm-admin`
command, which *is* admin-locked — worth confirming this is still wanted.

**Priority 4 (Low) — README is 36 bytes of UTF-16LE text with just a
title**, no setup/run instructions, and 3 env vars the code actually reads
(`ROSTER_URL`, `SENTRY_DSN`, `MGM_LIST_CHANNEL_ID`) aren't in
`.env.example` either.

**Code quality (Low):** `server.js` re-implements `upsertRegistration` and
several DB query helpers that already exist in `bot.js` instead of
importing them — two places to patch for one bug fix, and they're already
slightly inconsistent (`updateEventChannel` vs `updateListChannel` alias
confusion).

**Tests:** existing 6 tests (roster logic) all pass; the entire Express
app (register/withdraw/auth routes) has zero coverage.

---

## LifeOS

**Priority 1 (High) — vendored `pdf.js` is `3.11.174`, ~2 years old**, and
is the parser for **untrusted user-uploaded PDFs** in the `afscherming/`
tool. Mozilla has shipped security fixes to pdf.js since. Check the
advisories before relying on it further.

**Priority 2 (High, lower urgency) — vendored `three.js` is `r128`, ~5
years old** (current is ~r186). Less security-sensitive but a real
functionality/compatibility gap building up.

**Priority 3 (Medium) — possible SSRF via the `ics-proxy` edge function.**
The user-controlled calendar URL is passed straight through; the `health`
function is documented as restricted to public addresses, but nothing
confirms `ics-proxy` has the same restriction (its code isn't in this
repo).

**Priority 4 (Medium) — no CI or tests exist at all** for an app whose
core job is not losing user data (Supabase sync, merge-on-conflict logic,
corrupt-write recovery are all untested by construction, since nothing
exists to test them with).

**Docs drift (Medium):** README names two pg_cron jobs that don't exist
and omits the one that does (`lifeos-backup`); the `meter`/P1-energy-meter
feature and its tables are completely undocumented; the `afscherming/` app
(a second, fully separate PWA) isn't mentioned anywhere in the README;
`supabase-backups.sql` isn't in the setup steps even though the UI depends
on it; some "base tables" the main SQL file depends on are never created
by anything in this repo.

**Code quality (Low):** one dead code path (`weekModal`/`ACT.weekReview`,
unreachable), minor duplicated toggle-boilerplate and an inlined SVG
repeated 3x.

---

## ARC_farmer

**Priority 1 (High) — 3 of 51 tests are currently failing on `main`**,
pre-existing (not introduced by this session): building-template detection
for the "vuur" building scores 0.735 against an 0.85 threshold, across 3
different fixtures. This is a real, live regression in what the bot can
currently detect in-game.

**Priority 2 (Medium) — a different test file has a stale assertion**
masking real signal: `test_instellingen.py` expects 5 status keys, the
code has had 6 (`beloning` added later) since commit `c6e2c1c`. Fix the
test so it's checking the right thing again.

**Priority 3 (Medium) — unpinned `pip install` for opencv/pillow, and
`numpy` is used but never explicitly installed** (works today only because
opencv pulls it in transitively) — a reproducibility gap and a latent
breakage if that transitive pull ever changes.

**Priority 4 (Low) — the Supabase RPC functions backing the web control
panel** (`paneel_login`, `paneel_cmd`, etc.) aren't in this repo, so the
actual authorization/rate-limiting logic for remote bot control couldn't
be reviewed here — worth a follow-up audit directly against Supabase if
that's accessible.

**Code quality (Low):** the two-pass scale-search template-matching
algorithm is duplicated between `vind()` and `vind_ruim()` and has already
drifted in its parameters; `arc_farmer.py` is a 5,142-line single module
with ~20 shared mutable globals — not urgent to split, but worth keeping
in mind if it keeps growing.

Docs for this repo are accurate — no drift found.

---

## claude-video

Nothing urgent. This repo is in the best shape of the six.

**Priority 1 (Low) — no git tag `v0.3.2` exists** even though
`SKILL.md`/`plugin.json`/`CHANGELOG.md` all already claim `0.3.2` is
released (there's a `chore: release 0.3.2` commit on `main`). If that's
intentional for how `bradautomates/claude-video` ships, no action; if not,
push the missing tag so `release.yml` actually runs.

**Priority 2 (Low) — one doc drift:** `AGENTS.md`'s script list omits
`gemini.py` (the default transcription engine); `SKILL.md` already lists
it correctly. One-line fix.

**Tests:** 248 passed, 1 skipped (yt-dlp not installed in this sandbox —
expected). Build script (`build-skill.sh`) runs clean. Coverage gaps:
`whisper.py`'s HTTP retry/backoff path, `setup.py`'s WhisperX-install
branches, and `watch.py`'s Gemini dispatch path are all untested.

**Code quality (Low):** `frames.py` has ~20-60 lines of duplicated
fallback/cleanup/ffmpeg-command logic between `extract_scene_or_uniform`
and `extract_keyframes` — minor, same category as the rest of the
findings here.

**Security:** only informational notes (inherent SSRF-shape of a
general-purpose URL downloader, unsigned third-party installer script for
`uv` — both accepted/by-design, not bugs).

**Dependencies:** everything in sync and current (`torch`/`torchaudio`/
`whisperx` pins match whisperx's own stated requirements).
