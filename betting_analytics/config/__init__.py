"""Configuration module for betting analytics."""

import os
import yaml
from pathlib import Path
from typing import Dict, Any


class Config:
    """Configuration manager for betting analytics stack."""

    def __init__(self, config_path: str = None):
        """Initialize configuration.

        Args:
            config_path: Path to configuration YAML file
        """
        if config_path is None:
            config_path = Path(__file__).parent / "config.yaml"

        self.config_path = Path(config_path)
        self._config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot-notation key.

        Args:
            key: Configuration key in dot notation (e.g., 'odds_api.api_key')
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default

            if value is None:
                return default

        return value

    def __getitem__(self, key: str) -> Any:
        """Get configuration section."""
        return self._config.get(key)

    @property
    def odds_api_key(self) -> str:
        """Get Odds API key."""
        return self.get('odds_api.api_key')

    @property
    def odds_api_base_url(self) -> str:
        """Get Odds API base URL."""
        return self.get('odds_api.base_url')

    @property
    def sharp_books(self) -> list:
        """Get list of sharp sportsbooks."""
        return self.get('ev_calculation.sharp_books', [])

    @property
    def min_edge_percentage(self) -> float:
        """Get minimum edge percentage for +EV."""
        return self.get('ev_calculation.min_edge_percentage', 2.0)


# Global configuration instance
config = Config()
