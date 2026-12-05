from __future__ import annotations

import json
import subprocess

import pytest

from scripts import workspace_runtime_reconcile as cli


def test_disabled_runtime_reconcile_calls_no_remote_helpers(monkeypatch) -> None:
    def unexpected_call(script_relpath: str):
        raise AssertionError(f"disabled reconciliation called {script_relpath}")

    monkeypatch.setenv("WORKSPACE_DEV_MODE", "hybrid")
    monkeypatch.setenv("WORKSPACE_RUNTIME_RECONCILE_ENABLED", "0")
    monkeypatch.setattr(cli, "_run_backend_script", unexpected_call)

    artifact = cli.run_runtime_reconcile()

    assert artifact["overall_state"] == "advisory"
    assert artifact["summary"] == "runtime_reconcile_disabled"
    for name in ("db", "modal", "decodo"):
        assert artifact[name]["skipped"] is True
        assert artifact[name]["state"] == "advisory"
    assert artifact["modal"]["deployed"] is False


def test_load_json_file_defaults_when_artifact_missing(tmp_path) -> None:
    artifact = cli.load_json_file(tmp_path / "missing.json")

    assert artifact["overall_state"] == "ok"
    assert "render" not in artifact
    assert artifact["decodo"]["verify_only"] is True


def test_compute_overall_state_prefers_blocked() -> None:
    artifact = cli.default_artifact()
    artifact["db"]["state"] = "blocked"
    artifact["db"]["reason"] = "remote_only_history"
    artifact["decodo"]["state"] = "advisory"
    artifact["decodo"]["reason"] = "decodo_contract_mismatch"

    result = cli.compute_overall_state(artifact)

    assert result["overall_state"] == "blocked"
    assert result["summary"] == "remote_only_history"


def test_compute_overall_state_keeps_advisory_non_blocking() -> None:
    artifact = cli.default_artifact()
    artifact["decodo"]["state"] = "advisory"
    artifact["decodo"]["reason"] = "decodo_contract_mismatch"

    result = cli.compute_overall_state(artifact)

    assert result["overall_state"] == "advisory"
    assert result["summary"] == "decodo_contract_mismatch"
    assert cli.render_preflight_summary(result) == (
        "[preflight] Runtime reconcile ADVISORY (decodo_contract_mismatch; see make status)"
    )


def test_hybrid_remote_only_history_is_advisory() -> None:
    artifact = cli.default_artifact()
    artifact["db"]["state"] = "blocked"
    artifact["db"]["reason"] = "remote_only_history"
    artifact["db"]["remediation"] = "Use the migration history repair runbook."

    result = cli.allow_hybrid_startup_for_remote_only_history(artifact, workspace_mode="hybrid")
    result = cli.compute_overall_state(result)

    assert result["overall_state"] == "advisory"
    assert result["summary"] == "remote_only_history"
    assert result["db"]["hybrid_startup_allowed"] is True
    assert "Hybrid startup is allowed" in result["db"]["remediation"]


def test_compute_overall_state_renders_fixed_summary() -> None:
    artifact = cli.default_artifact()
    artifact["db"]["state"] = "fixed"
    artifact["db"]["applied_versions"] = ["20260422094500", "20260422111500"]
    artifact["modal"]["state"] = "fixed"

    result = cli.compute_overall_state(artifact)

    assert result["overall_state"] == "fixed"
    assert result["summary"] == "db=applied 2 migrations, modal=redeployed"
    assert cli.render_preflight_summary(result) == (
        "[preflight] Runtime reconcile FIXED (db=applied 2 migrations, modal=redeployed)"
    )


def test_runtime_reconcile_skips_modal_in_local_mode(monkeypatch) -> None:
    calls: list[str] = []

    def fake_run(script_relpath: str):
        calls.append(script_relpath)
        if script_relpath == "scripts/dev/reconcile_runtime_db.py":
            return 0, {"state": "ok"}
        if script_relpath == "scripts/dev/verify_external_runtime_contracts.py":
            return 0, {"decodo": {"state": "ok"}}
        raise AssertionError(f"unexpected helper call: {script_relpath}")

    monkeypatch.setenv("WORKSPACE_DEV_MODE", "local")
    monkeypatch.setenv("WORKSPACE_RUNTIME_RECONCILE_ENABLED", "1")
    monkeypatch.setattr(cli, "_run_backend_script", fake_run)

    artifact = cli.run_runtime_reconcile()

    assert "scripts/modal/reconcile_modal_runtime.py" not in calls
    assert artifact["modal"]["skipped"] is True
    assert artifact["modal"]["reason"] == "disabled_local_mode"


def test_runtime_reconcile_runs_modal_in_hybrid_mode(monkeypatch) -> None:
    calls: list[str] = []

    def fake_run(script_relpath: str):
        calls.append(script_relpath)
        if script_relpath == "scripts/dev/verify_external_runtime_contracts.py":
            return 0, {"decodo": {"state": "ok"}}
        return 0, {"state": "ok"}

    monkeypatch.setenv("WORKSPACE_DEV_MODE", "hybrid")
    monkeypatch.setenv("WORKSPACE_RUNTIME_RECONCILE_ENABLED", "1")
    monkeypatch.setattr(cli, "_run_backend_script", fake_run)

    cli.run_runtime_reconcile()

    assert "scripts/modal/reconcile_modal_runtime.py" in calls


def test_runtime_reconcile_allows_hybrid_remote_only_history(monkeypatch) -> None:
    calls: list[str] = []

    def fake_run(script_relpath: str):
        calls.append(script_relpath)
        if script_relpath == "scripts/dev/reconcile_runtime_db.py":
            return 1, {
                "state": "blocked",
                "reason": "remote_only_history",
                "remediation": "Use the migration history repair runbook.",
            }
        if script_relpath == "scripts/dev/verify_external_runtime_contracts.py":
            return 0, {"decodo": {"state": "ok"}}
        return 0, {"state": "ok"}

    monkeypatch.setenv("WORKSPACE_DEV_MODE", "hybrid")
    monkeypatch.setenv("WORKSPACE_RUNTIME_RECONCILE_ENABLED", "1")
    monkeypatch.setattr(cli, "_run_backend_script", fake_run)

    artifact = cli.run_runtime_reconcile()

    assert "scripts/modal/reconcile_modal_runtime.py" in calls
    assert artifact["overall_state"] == "advisory"
    assert artifact["summary"] == "remote_only_history"
    assert artifact["db"]["hybrid_startup_allowed"] is True


def test_main_writes_artifact_and_returns_nonzero_for_blocked(tmp_path, monkeypatch) -> None:
    artifact_path = tmp_path / "runtime-reconcile.json"
    blocked = cli.default_artifact()
    blocked["db"]["state"] = "blocked"
    blocked["db"]["reason"] = "remote_only_history"
    blocked = cli.compute_overall_state(blocked)

    monkeypatch.setattr(cli, "ARTIFACT_PATH", artifact_path)
    monkeypatch.setattr(cli, "run_runtime_reconcile", lambda: blocked)

    rc = cli.main(["--json"])

    assert rc == 1
    saved = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert saved["overall_state"] == "blocked"
    assert saved["summary"] == "remote_only_history"


def test_old_artifact_discards_retired_provider_and_summary(tmp_path) -> None:
    path = tmp_path / "runtime-reconcile.json"
    path.write_text(json.dumps({
        "overall_state": "blocked",
        "summary": "retired_provider_mismatch",
        "render": {"state": "blocked", "reason": "retired_provider_mismatch"},
        "decodo": {"state": "advisory", "reason": "decodo_contract_mismatch"},
    }))
    artifact = cli.load_json_file(path)
    assert "render" not in artifact
    assert artifact["overall_state"] == "advisory"
    assert artifact["summary"] == "decodo_contract_mismatch"


def test_runtime_reconcile_consumes_decodo_only_external_contract(monkeypatch) -> None:
    def fake_run(script_relpath: str):
        if script_relpath == "scripts/dev/verify_external_runtime_contracts.py":
            return 0, {"state": "advisory", "reason": "decodo_contract_mismatch",
                       "decodo": {"state": "advisory", "reason": "decodo_contract_mismatch"}}
        return 0, {"state": "ok"}
    monkeypatch.setenv("WORKSPACE_DEV_MODE", "hybrid")
    monkeypatch.setenv("WORKSPACE_RUNTIME_RECONCILE_ENABLED", "1")
    monkeypatch.setattr(cli, "_run_backend_script", fake_run)
    artifact = cli.run_runtime_reconcile()
    assert "render" not in artifact
    assert artifact["overall_state"] == "advisory"
    assert artifact["summary"] == "decodo_contract_mismatch"


@pytest.mark.parametrize("returncode,stdout", [
    (1, ""),
    (0, "private-token-in-output"),
    (0, '{"state": "blocked"}'),
    (0, '{"decodo": []}'),
    (0, '{"decodo": {"state": "unknown"}}'),
    (0, '{}'),
    (0, '{"decodo": {}}'),
    (1, '{"decodo": {"state": "ok"}}'),
])
def test_external_helper_failures_block_cli_artifact(
    tmp_path, monkeypatch, capsys, returncode, stdout
) -> None:
    artifact_path = tmp_path / "runtime-reconcile.json"
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command[1])
        if command[1] == "scripts/dev/verify_external_runtime_contracts.py":
            return subprocess.CompletedProcess(command, returncode, stdout, "private-token-in-stderr")
        return subprocess.CompletedProcess(command, 0, '{"state": "ok"}', "")

    monkeypatch.setenv("WORKSPACE_DEV_MODE", "hybrid")
    monkeypatch.setenv("WORKSPACE_RUNTIME_RECONCILE_ENABLED", "1")
    monkeypatch.setattr(cli, "ARTIFACT_PATH", artifact_path)
    monkeypatch.setattr(cli.subprocess, "run", fake_run)
    assert cli.main(["--json"]) == 1
    saved = json.loads(artifact_path.read_text())
    assert saved["overall_state"] == "blocked"
    assert saved["decodo"]["state"] == "blocked"
    assert "scripts/dev/verify_external_runtime_contracts.py" in calls
    assert "private-token" not in artifact_path.read_text() + capsys.readouterr().out


def test_helper_invalid_output_does_not_expose_raw_diagnostics(monkeypatch) -> None:
    monkeypatch.setattr(cli.subprocess, "run", lambda *args, **kwargs:
                        subprocess.CompletedProcess(args[0], 1, "private-token-stdout", "private-token-stderr"))
    rc, payload = cli._run_backend_script("scripts/dev/reconcile_runtime_db.py")
    assert rc == 1
    assert payload["state"] == "blocked"
    assert payload["reason"] == "script_output_invalid"
    assert "private-token" not in json.dumps(payload)
