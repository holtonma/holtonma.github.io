# Journal: Google sign-in for EyeOnMajors with rex-pair (2026-11-29)

First real feature built with rex-pair. Claude Code (Opus 5.5) planned and implemented; Codex
(`gpt-6-astra`, reasoning effort `medium`) reviewed. Repo: golfmajors (Rails 8, built-in auth).
Review RUN: `google-signin-r1`. Reviewed HEAD: `4c5bf94`.

## The ask

> Plan Google sign-in for EyeOnMajors. Start with a returning golfer who is already signed in and
> wants to connect Google. Make that easy to find, use plain language, and show which Google
> account was connected. They should still be able to use their password. … Preserve the
> golfer's existing groups and entries. Explain how you'll prevent duplicate accounts and what
> the golfer sees if they cancel or choose the wrong Google account. Send the plan to Codex
> through rex-pair before asking me to approve it.

Audience note: older clientele, so the flow had to be simple and the wording plain.

## Timeline

1. **Explore.** One Explore subagent mapped the auth (Rails 8 generator, no Devise, no
   OmniAuth), the invitation flow, the user FKs, tests and the front end. Notable finds: the
   invite "token" code path is dead code; invites actually work through
   `session[:return_to_after_authenticating]`.
2. **Notes location question.** Claude asked where to keep these notes. The user picked
   `~/git/holtonma.github.io/notes/`, which sits outside Hugo `content/`, so it's unpublished.
3. **Plan v1 written.**
4. **Pane hiccup.** The review pane was inside an interactive Codex session. Claude stopped and
   asked; the user said "exit it for me". `rex send-key ctrl-c` failed (the syntax is
   `ctrl+c`), then `ctrl+c ctrl+c` worked.
5. **Rounds 1–6** (below). Mid-review, the human asked: *"'email-only auto-linking is unsafe',
   can you explain what it found there? Security is a huge part of this implementation, also
   maintainability, as we want to add other auth types like Apple auth, facebook auth."* That
   led to the provider-adapter redesign in round 2.
6. **Gate block.** After round 4 Claude had folded in the fixes, so the gate said "the plan
   changed after round 4 was reviewed". The user chose round 5, then round 6, which came back
   SHIP.

## Rounds

| Round | Verdict | Wall time | What Codex found | What changed |
|---|---|---|---|---|
| 1 | HOLD | 1m29s | (H) Auto-linking on Google `email_verified` alone is unsafe for non-Gmail addresses. (H) OAuth callback could attach Google to whoever is signed in *now* (sign-out doesn't reset the Rails session). (M) Empty password reset "succeeds". (M) Missing conflict branch for a signed-out sign-in where the matched user already has a different Google account | Authoritative-email rule (Gmail, or `hd` equal to the domain); bind each attempt to the initiating session; reject blank resets; new refusal outcome |
| 2 | HOLD | 1m32s | (H) **Account pre-hijacking**: an attacker registers the victim's Gmail with a password (registration never verifies email), and the victim's later Google sign-in links into it while the attacker's password still works. (M) Binding check reads `Current.session` before it is restored (`allow_unauthenticated_access` skips the filter) | `users.email_verified_at`; auto-link needs both sides proven; reset destroys sessions; callback calls `resume_session` first. **Plus the human-requested multi-provider restructure** (adapters + provider-neutral `IdentityLinker`) |
| 3 | HOLD | 1m13s | (H) **The round-2 fix opened a hole**: request a reset link, change your email to the victim's, redeem the link, and the victim's address gets marked verified. (M) A stale cookie after session revocation makes every Google retry fail | Reset token tied to the salt **and** email; locked revalidation; record only live session IDs |
| 4 | HOLD | 1m04s | (H) Recovery keeps an attacker-attached Google identity. (M) The global `test/support/current_mock.rb` replaces `Current.user`, so the auth tests wouldn't exercise production behavior | Unverified-account recovery destroys identities; remove the global mock |
| 5 | HOLD | 40s | (H) Race: the attacker's callback passes its check, recovery commits, then the callback writes using stale authorization | Recheck and write under the same user lock; create the session row inside the transaction; deterministic pause/resume race tests |
| 6 | **SHIP** | 30s | (L) A stranded bullet ("destroy all sessions") under the linker section | None. The plan can't be edited after SHIP; handled during implementation as a password-reset-only step |

### Round 3: the fix that opened a hole

Codex cited the Rails 8.0.1 source on GitHub. Claude first assumed Rails wasn't installed on the
host (the app runs in Docker) and went with the citation. The user pointed out *"rails should
be installed... i think i'm using asdf"*. Reading the real gem source turned "Codex says" into
"verified":

> Lines 162–165 confirm what Codex found in round 3: a reset token is tied
>   only to the password salt, not to the email address.
>
>   generates_token_for :"#{attribute}_reset", expires_in: 15.minutes do
>     public_send(:"#{attribute}_salt")&.last(10)
>   end
>
>   So the email-swap attack is real against our Rails version. The fix in the
>   plan redefines generates_token_for :password_reset after
>   has_secure_password so the token also covers email_address. The later
>   definition replaces the default, so the existing password_reset_token and
>   find_by_password_reset_token! pick it up without other changes.

Source: `~/.asdf/installs/ruby/3.3.6/lib/ruby/gems/3.3.0/gems/activemodel-8.0.1/lib/active_model/secure_password.rb:162-165`.

**Blog angle:** each round's fix was the next round's attack surface (round 2 → round 3 →
round 4 → round 5). A second model with a fresh, adversarial read kept pulling on the thread.
The human kept steering: the security question, the multi-provider direction, the asdf
correction.

## Rounds & cost

Each round resumes the same Codex session (`codex exec resume`). The `turn.completed` usage at
the end of each `round-N.events.jsonl` **appears to be a running total for the session**, since
output grows about 1–2k per round. Per-round cost is the change from the previous row. *Confirm
against Codex's usage page before publishing.*

| Round | Input (running) | Cached | Output (running) | Reasoning (running) |
|---|---|---|---|---|
| 1 | 287,488 | 240,000 | 2,183 | 172 |
| 2 | 658,457 | 589,440 | 4,396 | 1,035 |
| 3 | 1,140,217 | 1,051,776 | 6,162 | 1,544 |
| 4 | 1,602,483 | 1,496,960 | 7,878 | 2,082 |
| 5 | 1,994,905 | 1,877,248 | 8,875 | 2,278 |
| 6 | 2,426,778 | 2,296,192 | 9,686 | 2,416 |

**Plan review total:** 6 rounds, about 7m28s of Codex wall time, about 2.43M input tokens (about
95% cached, so about 131k uncached) and about 9.7k output tokens.

Diff audits (same running totals; the Codex session continues):

| Audit | Input (running) | Cached | Output (running) | Reasoning (running) |
|---|---|---|---|---|
| diff-1 | 4,047,200 | 3,870,976 | 13,558 | 3,941 |
| diff-2 | 5,095,567 | 4,901,120 | 14,920 | 4,219 |
| diff-3 | 6,460,876 | 6,249,600 | 16,545 | 4,370 |

**Whole session (6 plan rounds + 3 diff audits, one resumed Codex session):** about 6.46M input
tokens (about 97% cached, so about 211k uncached), about 16.5k output tokens (about 4.4k
reasoning), and about 12 minutes of Codex wall time. The plan rounds took about 7.5 minutes,
the audits about 4.4. *Running totals; confirm against Codex's usage page.*

## Friction log

- Review pane left in interactive Codex, so Claude had to stop and ask.
- `ctrl-c` vs `ctrl+c` in `rex send-key`.
- rex-pair doesn't switch you into its session.
- No per-review effort setting.
- No per-round token accounting.
- The gate's hash-first rule makes the 4-round cap mostly theoretical when you fold in fixes.
- Claude initially looked for gems in the wrong place (Docker vs asdf).

## Code review (diff audits)

The human's prompt for this phase:

> Run the rex-pair diff review on the current EyeOnMajors changes. Use the same run ID and plan
> path as the plan review. On HOLD, verify each finding, fix the valid ones, rerun the tests, and
> send the updated diff back to Codex. Stop on SHIP or after three audits. Summarize what changed
> and anything still unresolved.

| Audit | Verdict | Wall time | Findings | What changed |
|---|---|---|---|---|
| diff-1 | HOLD | 2m29s | (H) **OAuth context not bound to the callback's state.** `omniauth-oauth2` 1.10 keeps several sign-ins in flight (one per `state`), so an older tab's callback could consume a newer attempt from another account. Codex reproduced it read-only against the installed gems. (M) A uniqueness-validation race raises `RecordInvalid`, not `RecordNotUnique`, so it escaped the rescue. (L) The "set a password" instruction pointed at the sign-in page, which redirects anyone already signed in. | Attempts are now stored per OAuth state (`lib/oauth_attempts.rb`, filed in `after_request_phase`, consumed by `params[:state]`). Both error types are rescued, with a deterministic test. A "Set a password" link was added in Settings. **New real-OAuth-state tests** (test mode off; only the token exchange, userinfo and tokeninfo are stubbed). |

| diff-2 | **SHIP** | 56s | All three diff-1 findings resolved. Codex ran a read-only smoke check of state-specific contexts, single consumption, and clearing on sign-out, plus `git diff --check`. | None |
| diff-3 | **SHIP** | 59s | Post-SHIP changes (green connected panel, sticky error messages site-wide, Google env pass-through in the staging/production compose files, docs). Codex ran `git diff --check`, compose YAML parsing, and isolated flash-controller checks. | None |

Notes from fixing diff-1:
- The plan review (6 rounds) didn't catch the multi-state issue. It lives in the gem's behavior
  (`store_sign_in` keyed by state), not in the plan text, and only the diff audit, reading real
  code against real gems, found it.
- Writing the real-state test exposed that my first stubs didn't take effect: the test made a
  **real HTTPS call to Google's token endpoint** (Google answered "Invalid Value"). The fix was
  to stub at the OAuth2 client layer and add a `Net::HTTP` guard that fails on any network call.
  Lesson: when you stub external calls, also stub the network itself, so a missed stub fails
  loudly instead of quietly calling the real service.
- Codex couldn't run `make test` (its sandbox blocks the Docker socket), so it reviewed by
  reading the code, plus read-only reproductions against the gems.

## Implementation

Branch `feature/google-sign-in` (from `main` at `4c5bf94`).

- **Environment detours:**
  - The suite normally runs in Docker (`make test`). Running it locally needed
    `PATH=~/.asdf/installs/ruby/3.3.6/bin:$PATH` (the shell defaulted to Ruby 4.0.9), the
    local `markholton` Postgres role, and `PARALLEL_WORKERS=1` (forked workers hung on macOS).
  - `main` had a pending migration (`add_error_message_to_scrapes`) that `schema.rb` didn't
    include. It's picked up in this branch.
- **Baseline on untouched `main`:** 134 runs, 88 tests already failing (stale scaffold tests,
  fixture problems). The bar: no new failures.
- **Sentry leak found:** `sentry-ruby` reads `SENTRY_DSN` from the environment by itself, and
  dotenv loads `.env` (the production DSN) into the test environment. Test errors tried to
  report to Sentry, and the TLS check failed. All later runs used `SENTRY_DSN=`.
- **Gem source checked before coding against it** (asdf gems, as the human taught us):
  - `omniauth-google-oauth2` only sets `info.email` when the address is verified, so the
    adapter reads `unverified_email` too.
  - OmniAuth's test mode does run `before_request_phase`.
  - OmniAuth 2.4 adds `allowed_hosts`. It's now set in production; not in the plan, but a cheap
    defense against a forged Host header.
- **Round-6 stranded bullet:** implemented as intended. All-session revocation lives only in
  `PasswordRecovery`; provider sign-in never deletes sessions.
- **Bugs that only a real browser found** (system test):
  - Disconnect via Turbo needs 303 redirects after DELETE.
  - The first-visit welcome modal intercepts clicks.
  - Selenium 4.27 against Chrome 158: native clicks on Disconnect don't register, and
    Capybara's teardown reset fails (`* is not a valid URL`). The test-stack upgrade is out of
    scope; Disconnect needs a manual browser check.
- **The suite pushed Rack::Attack past 100 requests per minute** and exposed a pre-existing
  crash in its logging subscriber (the payload is a Hash). Fixed the subscriber and disabled
  Rack::Attack in tests.
- **Result:** 197 runs. No new failures against the baseline, and 4 baseline failures now
  pass. The new suites (adapter contract, linker, race, passwords, integration) all pass.

## Real-Google testing on localhost (plain `bin/rails`, no Docker)

- **Setup:**
  - Homebrew Redis (the dev cache store needs it).
  - A `golfmajors_development` restored from the July 2025 production backup.
  - Google Cloud project "EyeOnMajors" under a separate project-owner Google account: an External consent
    screen in Testing, only the basic scopes, 3 test users, and an `EyeOnMajors dev` client
    with redirect URIs for localhost:3002 and localhost:9080.
- **First attempt "seemed to work" but didn't.** Google rejected the client secret
  (`invalid_client`), because the wrong value was pasted. The error toast vanished after
  5 seconds, so the human never saw it. Claude found it in the server log and checked the
  secret's *shape* (the `GOCSPX-` prefix, length, whitespace) without ever printing it.
- **Human UX feedback → changes:**
  - The connected state became a green panel with a check, the Google address, and "You can
    sign in with your password **or** with Google."
  - Error messages now stay until closed, with a large ×; confirmations still fade.
- **Hidden gotcha:** `public/assets` held **precompiled assets from July 2025** with a
  manifest, so Propshaft served stale JavaScript to dev *and* tests. Fixed with
  `assets:clobber` plus a Tailwind rebuild. It wasn't the cause of the Selenium Disconnect
  click issue, which persists.
- **Verified by the human with real Google:**
  - Disconnect works; after it, the human signed out and back in with the password only, then
    reconnected Google. This was the manual check the Selenium test couldn't do.
  - Connect from Settings (my personal Gmail), then sign in with Google, gets back the
    same account and groups.
  - Sign-up with Google (a second test Gmail account) creates a new account.

## Staging on the Mac mini

- **Staging wasn't running at all.** The Podman VM had 2 GB and production used about 1.5 GB,
  with no swap. Resized it to 6 GB, with a planned ~34 s production outage: a fresh `pg_dump`
  first, then a graceful stop (app tier, then data tier), resize, and a restart in
  dependency order. The mini has 24 GB of RAM.
- **Staging containers capped at 1 GB** each (`mem_limit`) so they can't starve production.
- **Deploy failed twice** with `server probably quit: unexpected EOF` and a Podman API panic
  in buildah's `StageExecutor.Copy`. It looked like a Podman bug. A **single plain
  `podman build`** exposed the real cause: `assets:precompile` died in
  `config/initializers/stripe.rb`, which logged `credentials.pretty_print_inspect` whenever
  the Stripe key was missing (always, in image builds with no master key). Adding the
  OmniAuth gems changed load order so that call started raising. Proven with throwaway
  worktrees: `main` passed and the branch failed. The fix also removed a latent "dump every
  secret to the log" bug. Not reviewed by Codex, because the 3-audit limit was used up.
- **Lesson:** when the build tool crashes, reproduce the build in its simplest form before
  blaming (or upgrading) the tool.
- **Hazard found:** staging and production share one Podman pod (`pod_golfmajors`), because
  `podman-compose` takes the project name from the folder. Networks and databases are
  separate (verified: the production DB had no new migrations), but staging deploys try to
  remove the shared pod. Today that failed harmlessly. Follow-up: give staging its own
  project name without renaming its volumes. Until then, avoid `make staging-down-podman`.
- **Staging is live:** `1565c07`, healthy apps, about 155 MB each against the 1 GB caps, and
  3.7 GB free in the VM. Its nginx health check reports unhealthy (pre-existing, cosmetic).
- **My own process slips:** I misread the "Up 3 minutes" status as a second production
  outage, and `brew outdated` triggered Homebrew's auto-update on the mini.

## Staging, real Google

- First staging attempt: same `invalid_client` mistake as dev (wrong secret pasted into
  `.env.staging`). The **sticky error message worked**: the human saw it this time. Claude
  read the staging app logs over SSH, checked the secret's shape, and redeployed after the
  fix.
- **It works on staging with real Google.**
- **Human UX catch:** signing up with Google using an email that already has an account
  said "sign in with your password this once…" without explaining *why*. Reworded to "You
  already have an EyeOnMajors account for X, but it isn't connected to Google yet. To
  connect it: sign in below with your password, then go to Settings and click Connect
  Google…" The sign-in form now also prefills that email. Deployed to staging as `a8168fe`.
  (Not Codex-reviewed; the audits were used up.)

- **Design question from testing:** after disconnecting Google, "Continue with Google" signed
  the human straight back in, through an automatic reconnect plus the security email.
  Claude proposed making disconnect stick (for clarity, and in case the Google account is
  compromised). The human chose to keep the current behavior: "the sign in the second time
  is really a reconnection." Documented as security rule 7 in `docs/sign_in_providers.md`.
  A good blog beat: the model offered the stricter option, and the product owner traded a
  little strictness for ergonomics, with the security email as the mitigation.

## Production

- **Near miss:** before pushing to `main`, Claude found `origin/main` was 16 commits ahead of
  the local `main` the branch was built on (the human's June/July work, already running in
  production as `b598319`). The feature had been branched from a stale `main`, because
  nobody had fetched first. A fast-forward was impossible. Claude merged `origin/main` into
  the feature (no conflicts; three files overlapped independently), reran the suite, deployed
  that exact combination to staging and smoke-tested it, and only then fast-forwarded `main`.
  **Lesson / rex-pair TODO:** `git fetch` and compare with `origin/<base>` at the start of
  every session, and before any deploy.
- **Production deployed `cd9e15c` without Google keys.** The workflow took its own backup
  first. Both migrations applied (`user_identities` exists; about 1,000 users intact). `/privacy` is
  live, all pages return 200, and the Google buttons are hidden.
- **Google console:** Branding privacy link set to `https://eyeonmajors.com/privacy`, and
  the app published (In production). The human uploaded a logo, which triggered brand
  verification; it was approved, then the branding was published.
- **Production keys:** added to `.env.production` by the human. Claude checked their shape
  and fingerprinted the client ID against dev's (different, so it's the production client).
  Reran the production deploy for a rolling recreate (with a backup), with no downtime.
- **Live:** "Continue with Google" shows on eyeonmajors.com. A request-phase probe shows
  `redirect_uri=https://eyeonmajors.com/auth/google_oauth2/callback`, the production
  client ID, `prompt=select_account`, and `scope=email profile`.

- **Verified by the human on production with real Google: "works on PROD!!"** That's the
  same day as the first prompt.

## Outcome

- **Plan:** 6 rounds (5 HOLD, then SHIP). **Code:** 3 diff audits (HOLD, SHIP, then SHIP again after post-SHIP UX changes).
- **What Codex caught, by phase:**
  - **Plan:** stale third-party emails, account switching mid-connect, account pre-hijacking,
    the email-swap reset attack (confirmed against the real Rails source), revoked-cookie
    lockout, recovery keeping an attacker's Google connection, the test mock hiding real
    `Current`, and the recovery-vs-callback race.
  - **Code:** multiple in-flight OAuth states (gem behavior the plan couldn't see), the
    `RecordInvalid` race, and a dead-end "set a password" instruction.
- **What only running the code caught (Claude):**
  - Turbo needs 303 redirects after DELETE.
  - The welcome modal intercepts clicks.
  - Selenium 4.27 vs Chrome 158 problems.
  - The crash in the Rack::Attack logging subscriber.
  - The production Sentry DSN leaking into tests via dotenv.
  - A test that silently called Google for real.
- **What the human steered:** the notes location, the multi-provider design, "explain the
  auto-link finding", the asdf correction, token accounting, recording the diff-review prompt,
  the Sentry fix, and the plain-Rails dev setup.
- **Open items:**
  - Upgrade selenium-webdriver/Capybara.
  - Real-Google tests on localhost:3002 and on staging.
  - Committed as `8ec2931` on `feature/google-sign-in` (55 files, +2214/−34). Not pushed yet;
    staging deploy (merge to `staging` + push) waits on the human.

