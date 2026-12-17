import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = PROJECT_ROOT / "config" / "settings.json"


DEFAULT_CONFIG = {
    "app_name": "ReconX",
    "version": "1.0.0",
    "timeout": 5,
    "max_threads": 10,
    "user_agent": "ReconX/1.0",
    "output_dir": "reports",
    "authorized_only": True
}


def load_config() -> dict:
    """Load application settings from JSON."""

    if not CONFIG_FILE.exists():
        return DEFAULT_CONFIG.copy()

    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as file:
            config = json.load(file)

        if not isinstance(config, dict):
            raise ValueError("Configuration must be a JSON object.")

        settings = DEFAULT_CONFIG.copy()
        settings.update(config)

        if not isinstance(settings["timeout"], (int, float)) or settings["timeout"] <= 0:
            raise ValueError("Timeout must be a positive number.")

        if not isinstance(settings["max_threads"], int) or settings["max_threads"] < 1:
            raise ValueError("Max threads must be a positive integer.")

        if not isinstance(settings["authorized_only"], bool):
            raise ValueError("authorized_only must be true or false.")

        return settings

    except (json.JSONDecodeError, OSError, ValueError) as error:
        raise RuntimeError(
            f"Could not load configuration: {error}"
        ) from error
