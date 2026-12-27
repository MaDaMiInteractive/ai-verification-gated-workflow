# AI in Action: Turning an AI Coding Agent into a Self-Policing, Verification-Gated Engineering Pipeline

A practical architecture and zero-dependency Python reference implementation showing how to turn an AI coding agent into a disciplined open-source contributor and freelance engineering pipeline.

## The Problem with "Vibe-Coded" Autonomous Agents

Most demos show an AI coding agent doing one heroic run: clone a repo, write a patch, open a PR. In real open-source bounty hunting and engineering automation, naive autonomy fails fast:

1. **False-positive "bounties"** — Scrapers match `$50` inside internal planning threads that explicitly say *"creates no funded bounty."*
2. **Dead-end PR swamps** — Agents burn time implementing an old issue that already has **50–113 open competing PRs**.
3. **Policy violations** — Repositories with `NO-AI` rules, DCO `Signed-off-by` requirements, or *"wait for maintainer assignment before starting"* policies reject uninvited PRs on sight.
4. **Silent breakage** — Agents claim "tests pass" without running the real test suite or leaving a clean git working tree.

Below is the **4-phase, verification-gated autonomous pipeline** we run in production, along with [`bounty_gate_poc.py`](bounty_gate_poc.py) you can execute immediately with Python 3.10+.

---

## System Architecture

```mermaid
flowchart TD
    A["Telegram Inbox + GitHub PRs/Issues + Superteam / Freelance"] --> B["Phase 1: SYNC — Read commands, check merges, reviews, and assignments first"]
    B --> C["Phase 2: SCOUT — Collect $10+ tasks, filter toolchain match, score freshness & competing PRs"]
    C --> D["Phase 3: GATE & EXECUTE — Read CONTRIBUTING.md, AGENTS.md, and comments"]
    D --> E{"Policy & Competition Gates"}
    E -->|"NO-AI policy"| F["Abort -> skipped_policy"]
    E -->|"Assignment required"| G["Post concise plan -> waiting_assignment (no PR)"]
    E -->|"Unfunded / false positive"| H["Abort -> skipped_manual"]
    E -->|"Crowded PR swamp (>5 PRs)"| I["Skip -> skipped_crowded"]
    E -->|"Clean & verified"| J["Minimal patch -> real tests (exit 0) -> clean git tree -> verify.json -> submit-pr gate"]
    J --> K["Phase 4: LEDGER & DASHBOARD — Update state/ledger.json, regenerate DASHBOARD.md, send Telegram alerts"]
```

---

## 5 Concrete Tactics That Save Hours (and Reputation)

### 1. Always sync existing commitments before scouting new work
Before searching for a single new task, the agent runs `sync` to inspect:
- New instructions from the human operator.
- Open PRs with `changes_requested` or merge conflicts (always fixed first).
- Maintainer questions waiting for replies.
- Issues that flipped from `waiting_assignment` to `assigned_ready`.

**Rule:** Never abandon an open review thread to chase a shinier bounty.

### 2. Separate "Discovery" from "Qualification"
In real runs, automatic scouting surfaces plenty of noisy candidates:
- Strategy issues mentioning `$50` often state inside comment threads: *"This invitation creates no funded bounty, payment promise or exclusive assignment."* Marked `skipped_manual` before touching code.
- Legacy bounties (`$20–$250`) regularly accumulate **40 to 113 open competing PRs per issue**. Skipped instead of flooding maintainers with duplicate PR #114.
- Active Solana/Python bounty programs enforce a strict **one active slot per account; wait for activation** policy — so the agent posts one crisp plan, prepares locally, and refuses to open uninvited PRs.

### 3. Enforce a hard local Verification Gate before `gh pr create`
Instead of letting the agent call `gh pr create` freely, PR submission passes through a deterministic Python gate (`submit-pr`) that refuses to open a PR unless:
- `verify.json` explicitly declares `"tests_passed": true` and `"ai_policy_checked": true`.
- Every command in `commands_run` recorded `"exit_code": 0`.
- `git status --porcelain` is completely empty on branch `fix/issue-<num>`.
- Daily cap (`MAX_SUBMISSIONS_PER_DAY`) and per-repo cap (`MAX_OPEN_PRS_PER_REPO`) are respected.

### 4. Keep a single durable JSON Ledger as agent memory
Stateless agents forget what they skipped yesterday and re-try the same dead issue every cycle. A plain JSON ledger (`state/ledger.json`) tracks every `task_id` across runs (`discovered`, `waiting_assignment`, `pr_submitted`, `changes_requested`, `won_merged`, `skipped_policy`, `skipped_manual`, `proposal_ready`), plus workdir, PR URL, and notes.

### 5. Be honest about AI assistance and respect trust boundaries
- Disclose AI assistance clearly when requested or required by repository rules.
- Never leak tokens, private keys, or wallet addresses into public issue/PR comments.
- Never bypass CAPTCHAs, OAuth gates, or anti-bot checks — when a platform lacks an API token or requires manual submission, package the proposal and standalone PoC under `deliverables/` for human review.

---

## Reproducible Setup & Verification

Run the included zero-dependency PoC:

```bash
python bounty_gate_poc.py
```

### Observed Output

```text
=== Phase 2/3: Candidate Routing ===
  opire:fake-strategy-issue      -> skipped_manual       (no confirmed funded bounty)
  gh:no-ai-repo#42               -> skipped_policy       (repository prohibits AI/LLM contributions)
  algora:legacy-swamp#273        -> skipped_crowded      (113 competing open PRs (> 5))
  gh:slot-repo#768               -> deferred_slot_limit  (one active/pending slot already held in repo)
  gh:slot-repo#726               -> waiting_assignment   (post concise plan and wait for maintainer activation)
  gh:fresh-repo#19               -> execute_now          (clean, funded, low-competition immediate-PR candidate)

=== Phase 3: PR Verification Gate ===
  bad_receipt  -> allowed=False, errors=['non-zero exit_code for command: pytest -q', 'working tree is not clean (git status --porcelain must be empty)']
  good_receipt -> allowed=True, sha256=<receipt-sha256>

ALL SELF-CHECKS PASSED.
```

---

## Key Lessons & Mistakes Avoided
- **Raw reward size is a trap.** A `$250` issue with 112 competing PRs has far lower expected value than a fresh `$40` issue with 0 PRs and an active maintainer.
- **Playbooks beat giant system prompts.** Putting exact CLI commands, exit-code gates, and refusal rules inside `AGENT_PLAYBOOK.md` keeps behavior consistent across scheduled model runs.
- **Human-in-the-loop at payout & anti-bot boundaries** delivers the majority of automation leverage with zero account-ban risk.

## Tools Referenced
- [Python 3.11+](https://www.python.org/)
- [GitHub REST API](https://docs.github.com/en/rest)
- [Superteam Earn](https://earn.superteam.fun/)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [Google Antigravity](https://antigravity.google/)

---

Built and shared for the Superteam Ukraine (`@SuperteamUKR`) "AI in Action: Share Your Workflows, Strategies & Setups" challenge. Licensed under the [MIT License](LICENSE).
