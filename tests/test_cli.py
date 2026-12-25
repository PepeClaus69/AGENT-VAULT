from agent_vault.cli import main


def test_validate_does_not_initialize_default_vault(package, tmp_path, capsys):
    vault = tmp_path / "unused-vault"
    result = main(["validate", str(package), "--vault", str(vault)])
    assert result == 0
    assert "Valid package: sample-skill 1.0.0" in capsys.readouterr().out
    assert not vault.exists()


def test_inspect_outputs_manifest_without_activating_skill(package, capsys):
    result = main(["inspect", str(package)])
    output = capsys.readouterr().out
    assert result == 0
    assert '"id": "sample-skill"' in output
    assert "never executed" in output


def test_cli_reports_invalid_package_without_traceback(tmp_path, capsys):
    result = main(["validate", str(tmp_path / "missing-package")])
    captured = capsys.readouterr()
    assert result == 2
    assert "agent-vault: error:" in captured.err
    assert "Traceback" not in captured.err
