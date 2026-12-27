"""Standalone PoC for 'AI in Action: Share Your Workflows, Strategies & Setups'.

Demonstrates the two core guardrails from our autonomous engineering pipeline:
1. Multi-gate task triage (rejecting fake bounties, NO-AI repos, and crowded PR swamps).
2. Hard PR verification gate (blocking PR submission unless real tests exited 0 and
   repository AI policy was explicitly checked).

Run:
    python bounty_gate_poc.py
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Candidate:
    task_id: str
    reward_usd: float
    language: str
    competing_prs: int
    requires_assignment: bool
    ai_banned: bool
    funding_confirmed: bool
    active_slot_held_in_repo: bool = False


SUPPORTED_LANGS = {"Python", "TypeScript", "JavaScript", "Rust", "HTML", "CSS", "Shell"}
MAX_COMPETING_PRS = 5


def route_candidate(c: Candidate) -> tuple[str, str]:
    if not c.funding_confirmed:
        return "skipped_manual", "no confirmed funded bounty"
    if c.ai_banned:
        return "skipped_policy", "repository prohibits AI/LLM contributions"
    if c.language not in SUPPORTED_LANGS:
        return "skipped_toolchain", f"unsupported local toolchain: {c.language}"
    if c.competing_prs > MAX_COMPETING_PRS:
        return "skipped_crowded", f"{c.competing_prs} competing open PRs (> {MAX_COMPETING_PRS})"
    if c.requires_assignment:
        if c.active_slot_held_in_repo:
            return "deferred_slot_limit", "one active/pending slot already held in repo"
        return "waiting_assignment", "post concise plan and wait for maintainer activation"
    return "execute_now", "clean, funded, low-competition immediate-PR candidate"


def verify_pr_receipt(receipt: dict[str, Any], git_status_porcelain: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if receipt.get("tests_passed") is not True:
        errors.append("tests_passed must be true")
    if receipt.get("ai_policy_checked") is not True:
        errors.append("ai_policy_checked must be true")
    commands = receipt.get("commands_run") or []
    if not commands:
        errors.append("at least one real command must be recorded in commands_run")
    for entry in commands:
        if entry.get("exit_code") != 0:
            errors.append(f"non-zero exit_code for command: {entry.get('cmd')}")
    if git_status_porcelain.strip():
        errors.append("working tree is not clean (git status --porcelain must be empty)")
    return len(errors) == 0, errors


def receipt_digest(receipt: dict[str, Any]) -> str:
    canonical = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def run_demo() -> None:
    samples = [
        Candidate("opire:fake-strategy-issue", 50.0, "TypeScript", 1, False, False, False),
        Candidate("gh:no-ai-repo#42", 120.0, "Python", 0, False, True, True),
        Candidate("algora:legacy-swamp#273", 30.0, "JavaScript", 113, False, False, True),
        Candidate("gh:slot-repo#768", 40.0, "Python", 0, True, False, True, active_slot_held_in_repo=True),
        Candidate("gh:slot-repo#726", 40.0, "Python", 0, True, False, True, active_slot_held_in_repo=False),
        Candidate("gh:fresh-repo#19", 75.0, "Python", 0, False, False, True),
    ]

    print("=== Phase 2/3: Candidate Routing ===")
    routed = {}
    for c in samples:
        decision, reason = route_candidate(c)
        routed[c.task_id] = decision
        print(f"  {c.task_id:30s} -> {decision:20s} ({reason})")

    assert routed["opire:fake-strategy-issue"] == "skipped_manual"
    assert routed["gh:no-ai-repo#42"] == "skipped_policy"
    assert routed["algora:legacy-swamp#273"] == "skipped_crowded"
    assert routed["gh:slot-repo#768"] == "deferred_slot_limit"
    assert routed["gh:slot-repo#726"] == "waiting_assignment"
    assert routed["gh:fresh-repo#19"] == "execute_now"

    bad_receipt = {
        "tests_passed": True,
        "ai_policy_checked": True,
        "commands_run": [{"cmd": "pytest -q", "exit_code": 1}],
    }
    ok_bad, bad_errors = verify_pr_receipt(bad_receipt, "M src/app.py\n")
    assert not ok_bad and len(bad_errors) == 2

    good_receipt = {
        "tests_passed": True,
        "ai_policy_checked": True,
        "commands_run": [{"cmd": "pytest -q", "exit_code": 0}],
        "acceptance_criteria_checked": ["handles empty input", "preserves public API"],
    }
    ok_good, good_errors = verify_pr_receipt(good_receipt, "")
    assert ok_good and not good_errors

    print("\n=== Phase 3: PR Verification Gate ===")
    print(f"  bad_receipt  -> allowed={ok_bad}, errors={bad_errors}")
    print(f"  good_receipt -> allowed={ok_good}, sha256={receipt_digest(good_receipt)}")
    print("\nALL SELF-CHECKS PASSED.")


if __name__ == "__main__":
    run_demo()
