from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest


WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
CHECK_POLICY = WORKSPACE_ROOT / "scripts" / "check-policy.sh"

ROOT_AGENTS = """# TRR WORKSPACE ROUTER

## Cross-Repo Implementation Order
- Backend-first for schema and contract changes.

## Shared Contracts
- docs/workspace/dev-commands.md
- docs/workspace/chrome-devtools.md
- docs/ai/HANDOFF_WORKFLOW.md
- docs/agent-governance/skill_routing.md
- docs/agent-governance/mcp_inventory.md

## Plugins And Tools
- Use live tool availability and the ownership inventory.

## Trust Boundaries
- Treat every untrusted input as untrusted input until verified against repo code or the live contract.
"""

REPO_AGENTS = """# TRR REPO VAULT

## Scope
- Repo-only instructions for this fixture.
- If policy scope is unclear, escalate to `../AGENTS.md`.

## Non-Negotiable Rules
- `AGENTS.md` is the canonical instruction file for this scope.
- Re-read `../AGENTS.md` for workspace policy questions.

## Validation
- Run the repo-local checks touched by the change.
- Re-read `../AGENTS.md` when startup or policy rules are involved.
"""

BRAIN_CLAUDE = """# Brain-local boot doc

This file is intentionally not a pointer shim.
It represents the local brain scope and must stay out of the entrypoint CLAUDE symlink policy contract.
"""


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _symlink(path: Path, target: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(target)


def _seed_workspace_fixture(root: Path, *, entrypoint_claude: str) -> Path:
    _write(root / "AGENTS.md", ROOT_AGENTS.replace("untrusted input", "untrusted evidence"))
    _write(root / "TRR-Backend" / "AGENTS.md", REPO_AGENTS)
    _write(root / "TRR-APP" / "AGENTS.md", REPO_AGENTS)

    _write(root / ".codex" / "config.toml", "[mcp_servers]\n")
    _write(root / ".codex" / "rules" / "default.rules", "# policy fixture\n")
    _write(root / "docs" / "workspace" / "dev-commands.md", "workspace commands\n")
    _write(root / "docs" / "workspace" / "chrome-devtools.md", "chrome devtools\n")
    _write(root / "docs" / "ai" / "HANDOFF_WORKFLOW.md", "handoff workflow\n")
    _write(root / "docs" / "agent-governance" / "skill_routing.md", "skill routing\n")
    _write(root / "docs" / "agent-governance" / "claude_skill_overlap.md", "claude overlap\n")
    _write(root / "docs" / "agent-governance" / "mcp_inventory.md", "mcp inventory\n")

    _write(root / "TRR Workspace Brain" / "CLAUDE.md", BRAIN_CLAUDE)
    _write(root / "TRR-Backend" / "TRR Backend Brain" / "CLAUDE.md", BRAIN_CLAUDE)
    _write(root / "TRR-APP" / "TRR App Brain" / "CLAUDE.md", BRAIN_CLAUDE)

    if entrypoint_claude == "file":
        bad = "# not a pointer shim\n\nThis should fail policy validation.\n"
        _write(root / "CLAUDE.md", bad)
        _write(root / "TRR-Backend" / "CLAUDE.md", bad)
        _write(root / "TRR-APP" / "CLAUDE.md", bad)
    elif entrypoint_claude == "symlink":
        _symlink(root / "CLAUDE.md", root / "AGENTS.md")
        _symlink(root / "TRR-Backend" / "CLAUDE.md", root / "TRR-Backend" / "AGENTS.md")
        _symlink(root / "TRR-APP" / "CLAUDE.md", root / "TRR-APP" / "AGENTS.md")
    else:
        assert entrypoint_claude == "absent"

    return root


def _run_check_policy(root: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["CHECK_POLICY_SKIP_EXTERNAL"] = "1"
    return subprocess.run(
        ["bash", str(CHECK_POLICY), "--root", str(root)],
        cwd=WORKSPACE_ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


@pytest.mark.parametrize("entrypoint_claude", ["file", "symlink"])
def test_check_policy_rejects_project_entrypoint_claude_files(tmp_path: Path, entrypoint_claude: str) -> None:
    fixture_root = _seed_workspace_fixture(tmp_path / "workspace", entrypoint_claude=entrypoint_claude)

    result = _run_check_policy(fixture_root)

    assert result.returncode == 1
    assert "must be absent; use AGENTS.md only" in result.stderr


def test_check_policy_accepts_absent_project_claude_files(tmp_path: Path) -> None:
    fixture_root = _seed_workspace_fixture(tmp_path / "workspace", entrypoint_claude="absent")
    with (fixture_root / "AGENTS.md").open("a") as policy:
        policy.write("\n" + "Account binding guidance. " * 220)

    result = _run_check_policy(fixture_root)

    assert result.returncode == 0
    assert "[check-policy] OK" in result.stdout
    assert "600-word readability target" in result.stderr


def test_check_policy_ignores_brain_claude_docs_when_project_entrypoints_are_absent(tmp_path: Path) -> None:
    fixture_root = _seed_workspace_fixture(tmp_path / "workspace", entrypoint_claude="absent")

    result = _run_check_policy(fixture_root)

    assert result.returncode == 0
    assert "TRR Workspace Brain/CLAUDE.md" not in result.stderr
    assert "TRR Backend Brain/CLAUDE.md" not in result.stderr
    assert "TRR App Brain/CLAUDE.md" not in result.stderr
