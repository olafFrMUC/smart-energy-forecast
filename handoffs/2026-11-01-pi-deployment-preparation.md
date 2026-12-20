# Handoff: Raspberry Pi deployment preflight and preparation

## Completion note (Coordinator, 2026-11-01)
- **DEPLOYED AND VERIFIED on Raspberry Pi 5.** SSH key auth, official Docker 29.9.2/Compose 5.7.0, clean dedicated clone at `92ca459`, secret `.env` mode600 without output, ARM64 backend/frontend images; backend healthy, frontend up.
- LAN health/UI PASS, all five series 672 values in `live_weather_market_derived_co2`; disabled valid-key external call 403 without secret leakage. Pi forecast generation 0.201597 s. BKL-004 closed; BKL-005 remains only x86_64/cloud. Registrar recorded CHG-015 and corrected sudo Compose docs.
- Coordinator verified 141 nodes/658 edges, 3 BKL, 0 uncovered BEH, known CHG-004 orphan only and clean diff-check. No Electricity Maps/physical-browser/cloud claims. Evidence/docs are UNCOMMITTED pending Owner approval.

## Project & entry
- Project: `apps/smart-energy-forecast`.
- Target: `your-user@raspberrypi.local`; intended source commit `92ca459` on
  `origin/main`. Product procedure: `src/README.md`.

## Current preflight evidence (2026-11-01)

- **SSH KEY AUTH PASS:** `your-user@raspberrypi.local` accepts the existing local
  `your-ssh-key` key with `IdentitiesOnly=yes` after the Owner
  installed the full public key. No SSH agent or password is used by the agent.
- **Platform PASS:** Debian 12 bookworm, Linux aarch64, 4 CPUs, 7.9 GiB RAM
  (4.3 GiB available), 94 GiB free disk. Python 3.11.2, Node 24.22.2/npm
  11.19.1, git 2.39.5 and curl are present.
- **Blocker:** `docker` and `docker compose` are not installed; docker systemd
  service is inactive. Passwordless `sudo -n true` succeeds.
- No existing `smart-energy-forecast` checkout was found under `/home/your-user`;
  ports 3000 and 8000 are free. No remote files, packages, containers or
  configuration have been changed by the agent.

## Task after SSH authentication is repaired

1. Run read-only preflight: `id`, OS release, `uname -m`, CPU/RAM/disk,
   `docker version`, `docker compose version`, `git --version`, `curl --version`.
   Require ARM64-compatible resources and supported Docker/Compose before build.
2. Check for existing product checkouts/services/ports 3000/8000 without
   deleting or overwriting Owner work. If a product checkout exists, deployment
   hygiene is mandatory: `git -C <path> remote -v`, `git -C <path> log -1`,
   `git -C <path> status`. It must be a real clone with the expected GitHub
   remote; drift is a finding, never silently worked around.
3. If no checkout exists, clone
   `https://github.com/your-github-user/smart-energy-forecast.git` into the Owner-approved
   home-directory location and verify `HEAD = 92ca459` or an explicitly newer
   approved commit, correct remote and clean status.
4. Prepare `src/.env` locally on the Pi with a fresh Owner secret, never print or
   commit it: live mode, local profile, fixed API key, external access disabled.
   Do not deploy before separate explicit Owner go.
5. On Owner go: `docker compose up --build -d`; verify image/container status,
   backend health, five 672-value series, actual data-mode labels, UI via LAN,
   forecast performance and relevant TC-014/BEH evidence. Update BKL-004/005 and
   Phase06/08 only from actual results. Rollback: stop new Compose services and
   restore the prior clean checkout/containers if any; never delete unknown
   Owner data.

Done criterion for this preparation unit currently: platform/authentication
preflight is PASS; Docker installation is the only named environment blocker.
Next Owner approval bundle: install official Docker Engine/Compose for Debian
bookworm ARM64 using the Docker apt repository; clone into
`/home/your-user/smart-energy-forecast`; verify remote/HEAD/clean status; create a
secret `.env` without printing it; build/start Compose; run health/UI/672-value/
performance checks and record BKL-004/005 evidence. No deployment claim yet.

**Artifact impact:** `none (deployment preparation handoff only; no product or
observable-behaviour change)`.

Abort condition: <=3 targeted authentication/environment attempts per access
route, then STOP and report. No password prompts in the agent tool, no brute
force, no long-running SSH sessions.

## Estimate
- Duration: S (<1 h) after authentication works; ARM build may extend it.
- Token cost: ~EUR 1-2 estimate.
- Server cost: EUR 0 additional; existing Owner Pi.
- Uncertainty: SSH key setup, Docker installation state, ARM build resources.
- Model class: standard Coordinator/Deployment File-Holder.

## Boundaries
- No actual deployment yet, no secrets in chat/git/logs, no internet exposure
  of ports 3000/8000, no Electricity Maps call, no destructive cleanup.
- Deployment and any later commits/pushes require separate Owner approval.
