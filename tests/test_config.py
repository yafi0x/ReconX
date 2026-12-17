import json

import pytest

from reconx import config as config_module


def write_config(tmp_path, content):
    config_file = tmp_path / "settings.json"
    config_file.write_text(content, encoding="utf-8")
    return config_file


def test_load_config_returns_defaults_when_file_is_missing(tmp_path, monkeypatch):
    missing_file = tmp_path / "missing.json"
    monkeypatch.setattr(config_module, "CONFIG_FILE", missing_file)

    settings = config_module.load_config()

    assert settings == config_module.DEFAULT_CONFIG
    assert settings is not config_module.DEFAULT_CONFIG


def test_load_config_merges_file_values_with_defaults(tmp_path, monkeypatch):
    config_file = write_config(
        tmp_path,
        json.dumps({"timeout": 12, "output_dir": "custom-reports"}),
    )
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)

    settings = config_module.load_config()

    assert settings["timeout"] == 12
    assert settings["output_dir"] == "custom-reports"
    assert settings["app_name"] == config_module.DEFAULT_CONFIG["app_name"]
    assert settings["max_threads"] == config_module.DEFAULT_CONFIG["max_threads"]


def test_load_config_does_not_mutate_default_settings(tmp_path, monkeypatch):
    config_file = write_config(tmp_path, json.dumps({"timeout": 15}))
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)
    original_defaults = config_module.DEFAULT_CONFIG.copy()

    config_module.load_config()

    assert config_module.DEFAULT_CONFIG == original_defaults


def test_load_config_rejects_invalid_json(tmp_path, monkeypatch):
    config_file = write_config(tmp_path, "{invalid json")
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)

    with pytest.raises(RuntimeError, match="Could not load configuration"):
        config_module.load_config()


def test_load_config_rejects_non_object_json(tmp_path, monkeypatch):
    config_file = write_config(tmp_path, json.dumps(["not", "an", "object"]))
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)

    with pytest.raises(RuntimeError, match="Configuration must be a JSON object"):
        config_module.load_config()


@pytest.mark.parametrize("timeout", [0, -1, "five"])
def test_load_config_rejects_invalid_timeout(tmp_path, monkeypatch, timeout):
    config_file = write_config(tmp_path, json.dumps({"timeout": timeout}))
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)

    with pytest.raises(RuntimeError, match="Timeout must be a positive number"):
        config_module.load_config()


@pytest.mark.parametrize("max_threads", [0, -1, 1.5])
def test_load_config_rejects_invalid_max_threads(tmp_path, monkeypatch, max_threads):
    config_file = write_config(tmp_path, json.dumps({"max_threads": max_threads}))
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)

    with pytest.raises(RuntimeError, match="Max threads must be a positive integer"):
        config_module.load_config()


@pytest.mark.parametrize("authorized_only", ["true", 1, None])
def test_load_config_rejects_non_boolean_authorized_only(
    tmp_path, monkeypatch, authorized_only
):
    config_file = write_config(
        tmp_path,
        json.dumps({"authorized_only": authorized_only}),
    )
    monkeypatch.setattr(config_module, "CONFIG_FILE", config_file)

    with pytest.raises(RuntimeError, match="authorized_only must be true or false"):
        config_module.load_config()
