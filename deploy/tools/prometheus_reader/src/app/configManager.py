import logging
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages configuration loading and validation."""

    def __init__(self, config_path: str | Path):
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load configuration from YAML file."""
        try:
            with self.config_path.open("r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f) or {}
            logger.info("Configuration loaded from %s", self.config_path)
            self._validate()
        except FileNotFoundError:
            logger.error("Config file not found: %s", self.config_path)
            raise
        except yaml.YAMLError as exc:
            logger.error("Invalid YAML in config file: %s", exc)
            raise

    def _validate(self) -> None:
        """Validate configuration structure."""
        if "prometheus" not in self.config:
            raise ValueError("Missing required config key: prometheus")

        if (
            not isinstance(self.config["prometheus"], list)
            or len(self.config["prometheus"]) == 0
        ):
            raise ValueError("Prometheus config must be a non-empty list")

        logger.info("Configuration validated successfully")

    def get_prometheus(self, name: str) -> Optional[Dict[str, Any]]:
        """Get Prometheus config by name."""
        for prom in self.config.get("prometheus", []):
            if prom.get("name") == name:
                return prom
        return None
