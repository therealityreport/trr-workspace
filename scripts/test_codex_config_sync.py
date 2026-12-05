from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "codex-config-sync.sh"

PROJECT_CONFIG = '''
personality = "pragmatic"
project_doc_max_bytes = 65536
project_doc_fallback_filenames = []
[mcp_servers.next-devtools]
command = "npx"
args = ["-y", "next-devtools-mcp@latest"]
startup_timeout_ms = 20000
env = { NEXT_TELEMETRY_DISABLED = "1" }
[plugins."supabase-projects@local-plugins".mcp_servers.supabase_trr]
enabled = true
[plugins."supabase-projects@local-plugins".mcp_servers.supabase_thb_bbl]
enabled = false
'''


def _install_universal_role_doctor(home: Path) -> Path:
    doctor = (
        home
        / ".codex"
        / "skills"
        / "subagent-routing"
        / "scripts"
        / "sync-universal-roles.py"
    )
    doctor.parent.mkdir(parents=True, exist_ok=True)
    doctor.write_text(
        "import json\n"
        "print(json.dumps({'status': 'ok', 'mode': 'check'}))\n",
        encoding="utf-8",
    )
    return doctor


def _run_sync(action: str, home: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["CODEX_HOME"] = str(home / ".codex")
    env["CODEX_CONFIG_FILE"] = str(home / ".codex" / "config.toml")
    env["CODEX_UNIVERSAL_ROLE_DOCTOR"] = str(_install_universal_role_doctor(home))
    project_config = home / "project-config.toml"
    if not project_config.exists():
        project_config.write_text(PROJECT_CONFIG, encoding="utf-8")
    env["CODEX_PROJECT_CONFIG_FILE"] = str(project_config)
    return subprocess.run(
        ["/bin/bash", str(SCRIPT), action],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_bootstrap_accepts_tracked_project_mcp_servers() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        temp_root = Path(tmp) / "workspace"
        (temp_root / "scripts").mkdir(parents=True)
        (temp_root / "config" / "codex").mkdir(parents=True)
        (temp_root / ".codex").mkdir(parents=True)

        temp_script = temp_root / "scripts" / SCRIPT.name
        shutil.copy2(SCRIPT, temp_script)
        shutil.copy2(
            ROOT / "config" / "codex" / "user-bootstrap.toml.tmpl",
            temp_root / "config" / "codex" / "user-bootstrap.toml.tmpl",
        )
        project_config = PROJECT_CONFIG
        (temp_root / ".codex" / "config.toml").write_text(project_config, encoding="utf-8")

        home = Path(tmp) / "home"
        (home / ".codex").mkdir(parents=True)
        (home / ".codex" / "config.toml").write_text('model = "gpt-5.6-sol"\n', encoding="utf-8")
        env = os.environ.copy()
        env["HOME"] = str(home)
        env["CODEX_HOME"] = str(home / ".codex")
        env["CODEX_CONFIG_FILE"] = str(home / ".codex" / "config.toml")
        env["CODEX_UNIVERSAL_ROLE_DOCTOR"] = str(_install_universal_role_doctor(home))
        result = subprocess.run(
            ["/bin/bash", str(temp_script), "bootstrap"],
            cwd=temp_root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    assert result.returncode == 0, result.stderr
    assert "Validation OK" in result.stdout


def test_validate_allows_user_level_model_reasoning_effort() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()

        bootstrap = _run_sync("bootstrap", home)
        assert bootstrap.returncode == 0, bootstrap.stderr

        config = codex_home / "config.toml"
        config_text = config.read_text(encoding="utf-8")
        first_table = config_text.index("\n[")
        config.write_text(
            config_text[:first_table] + '\nmodel_reasoning_effort = "high"\n' + config_text[first_table:],
            encoding="utf-8",
        )

        result = _run_sync("validate", home)

    assert result.returncode == 0, result.stderr
    assert "Validation OK" in result.stdout


def test_bootstrap_preserves_personal_settings_and_capabilities() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()
        config = codex_home / "config.toml"
        config.write_text(
            """
model = "gpt-5.5"
personality = "pragmatic"
approval_policy = "never"
sandbox_mode = "danger-full-access"
model_reasoning_effort = "high"

[features]
memories = true

[mcp_servers.context7]
command = "custom-context7"
enabled = false

[mcp_servers.supabase]
url = "https://example.invalid/mcp"

[plugins."custom-plugin"]
enabled = false
""".strip()
            + "\n",
            encoding="utf-8",
        )

        result = _run_sync("bootstrap", home)
        config_text = config.read_text(encoding="utf-8")

    assert result.returncode == 0, result.stderr
    assert "Bootstrapped user config" in result.stdout
    parsed = tomllib.loads(config_text)
    assert parsed["model_reasoning_effort"] == "high"
    assert parsed["model"] == "gpt-5.5"
    assert parsed["mcp_servers"]["context7"] == {"command": "custom-context7", "enabled": False}
    assert parsed["mcp_servers"]["supabase"]["url"] == "https://example.invalid/mcp"
    assert parsed["plugins"]["custom-plugin"]["enabled"] is False
    assert "memories = true" in config_text
    assert f'[projects."{ROOT}"]' in config_text


def test_validate_allows_disabled_named_skill_config() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()

        bootstrap = _run_sync("bootstrap", home)
        assert bootstrap.returncode == 0, bootstrap.stderr

        config = codex_home / "config.toml"
        with config.open("a", encoding="utf-8") as handle:
            handle.write(
                '\n[skills]\n'
                'config = [{ name = "andrej-karpathy-skills:karpathy-guidelines", enabled = false }]\n'
            )

        result = _run_sync("validate", home)

    assert result.returncode == 0, result.stderr
    assert "Validation OK" in result.stdout


def test_validate_allows_implicit_enabled_and_integral_float_timeouts() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()

        bootstrap = _run_sync("bootstrap", home)
        assert bootstrap.returncode == 0, bootstrap.stderr

        config = codex_home / "config.toml"
        with config.open("a", encoding="utf-8") as handle:
            handle.write('\n[mcp_servers.custom]\ncommand = "custom-tool"\nstartup_timeout_sec = 45.0\ntool_timeout_sec = 120.0\n')

        result = _run_sync("validate", home)

    assert result.returncode == 0, result.stderr
    assert "Validation OK" in result.stdout


def test_validate_accepts_user_owned_context7_mcp_config() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()

        bootstrap = _run_sync("bootstrap", home)
        assert bootstrap.returncode == 0, bootstrap.stderr

        config = codex_home / "config.toml"
        raw = 'command = "npx"\nargs = ["-y", "@upstash/context7-mcp"]'
        with config.open("a", encoding="utf-8") as handle:
            handle.write('\n[mcp_servers.context7]\n' + raw + '\n')

        result = _run_sync("validate", home)

    assert result.returncode == 0, result.stderr
    assert "Validation OK" in result.stdout


def test_bootstrap_preserves_user_owned_context7_mcp_config() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()

        bootstrap = _run_sync("bootstrap", home)
        assert bootstrap.returncode == 0, bootstrap.stderr

        config = codex_home / "config.toml"
        raw = 'command = "npx"\nargs = ["-y", "@upstash/context7-mcp"]'
        with config.open("a", encoding="utf-8") as handle:
            handle.write('\n[mcp_servers.context7]\n' + raw + '\n')
        original_text = config.read_text(encoding="utf-8")

        repair = _run_sync("bootstrap", home)
        repaired_text = config.read_text(encoding="utf-8")

    assert repair.returncode == 0, repair.stderr
    assert repaired_text == original_text


def test_bootstrap_reports_invalid_service_tier_without_changing_it() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        codex_home = home / ".codex"
        codex_home.mkdir()

        bootstrap = _run_sync("bootstrap", home)
        assert bootstrap.returncode == 0, bootstrap.stderr

        config = codex_home / "config.toml"
        config_text = config.read_text(encoding="utf-8")
        first_table = config_text.index("\n[")
        config.write_text(
                config_text[:first_table] + '\nservice_tier = "unsupported"\n' + config_text[first_table:],
            encoding="utf-8",
        )

        repair = _run_sync("bootstrap", home)
        repaired_text = config.read_text(encoding="utf-8")

    assert repair.returncode == 1
    assert "service_tier must be one of" in repair.stderr
    assert 'service_tier = "unsupported"' in repaired_text


def test_validate_preserves_global_supabase_plugin_off() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        result = _run_sync("bootstrap", home)
        assert result.returncode == 0, result.stderr
        config = home / ".codex/config.toml"
        with config.open("a") as handle:
            handle.write('\n[plugins."supabase-projects@local-plugins"]\nenabled = false\n')
        result = _run_sync("validate", home)
        assert result.returncode == 0, result.stderr
        assert tomllib.loads(config.read_text())["plugins"]["supabase-projects@local-plugins"]["enabled"] is False


def test_validate_rejects_project_supabase_toggle_or_wrong_selection() -> None:
    for suffix in (
        '\n[plugins."supabase-projects@local-plugins"]\nenabled = true\n',
        '\n[mcp_servers.supabase]\nurl = "https://example.invalid/mcp"\n',
    ):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            assert _run_sync("bootstrap", home).returncode == 0
            (home / "project-config.toml").write_text(PROJECT_CONFIG + suffix)
            result = _run_sync("validate", home)
            assert result.returncode == 1, result.stdout
            assert "Supabase owner" in result.stderr or "no longer allowed" in result.stderr
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        assert _run_sync("bootstrap", home).returncode == 0
        (home / "project-config.toml").write_text(PROJECT_CONFIG.replace("enabled = true", "enabled = false"))
        result = _run_sync("validate", home)
        assert result.returncode == 1
        assert "supabase_trr" in result.stderr


def test_check_codex_validates_plugin_bindings_without_mcp_list_plugin_rows() -> None:
    import json

    for enabled, wrong_binding in ((True, False), (False, False), (True, True)):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            assert _run_sync("bootstrap", home).returncode == 0
            config = home / ".codex/config.toml"
            with config.open("a") as handle:
                handle.write('\n[plugins."supabase-projects@local-plugins"]\nenabled = ' + str(enabled).lower() + '\n')
                for server in ("supabase_thb_bbl", "supabase_trr"):
                    handle.write(f'\n[plugins."supabase-projects@local-plugins".mcp_servers.{server}]\nenabled = false\n')
            root = home / ".codex/plugins/cache/local-plugins/supabase-projects/local"
            (root / ".codex-plugin").mkdir(parents=True)
            (root / ".codex-plugin/plugin.json").write_text(json.dumps({"mcpServers": "./.mcp.json"}))
            features = "docs%2Caccount%2Cdatabase%2Cdebugging%2Cdevelopment%2Cfunctions%2Cbranching%2Cstorage"
            declarations = {}
            for server, project, token in (
                ("supabase_thb_bbl", "aywqykmrlgzgdhaysajr", "THB_BBL_SUPABASE_ACCESS_TOKEN"),
                ("supabase_trr", "vwxfvzutyufrkhfgoeaa", "TRR_SUPABASE_ACCESS_TOKEN"),
            ):
                declarations[server] = {"url": f"https://mcp.supabase.com/mcp?project_ref={project}&features={features}", "bearer_token_env_var": token}
            if wrong_binding:
                declarations["supabase_trr"]["bearer_token_env_var"] = "THB_BBL_SUPABASE_ACCESS_TOKEN"
            (root / ".mcp.json").write_text(json.dumps({"mcpServers": declarations}))
            bin_dir = home / "bin"
            bin_dir.mkdir()
            codex = bin_dir / "codex"
            codex.write_text('''#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
if args[:2] == ["mcp", "list"]:
    print(json.dumps([{"name": "next-devtools", "enabled": True}]))
else:
    forbidden = args[-3:] == ["git", "reset", "--hard"] or any("--force" in arg for arg in args)
    print(json.dumps({"decision": "forbidden" if forbidden else "allow"}))
''')
            codex.chmod(0o755)
            env = os.environ.copy()
            env.update({"HOME": str(home), "CODEX_HOME": str(home / ".codex"), "CODEX_CONFIG_FILE": str(config), "CODEX_PROJECT_CONFIG_FILE": str(home / "project-config.toml"), "CODEX_UNIVERSAL_ROLE_DOCTOR": str(_install_universal_role_doctor(home)), "PATH": str(bin_dir) + os.pathsep + env["PATH"]})
            result = subprocess.run(["/bin/bash", str(ROOT / "scripts/check-codex.sh")], cwd=ROOT, env=env, capture_output=True, text=True)
            assert result.returncode == (1 if wrong_binding else 0), result.stderr
            if wrong_binding:
                assert "incorrect bindings" in result.stderr
            elif not enabled:
                assert "disabled by user" in result.stdout
