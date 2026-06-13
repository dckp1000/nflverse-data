"""Tests for Config."""

import os
import tempfile
import pytest
import yaml
from pathlib import Path
from betting_analytics.config import Config


SAMPLE_CONFIG = {
    "odds_api": {
        "api_key": "test-api-key",
        "base_url": "https://api.the-odds-api.com/v4",
    },
    "ev_calculation": {
        "sharp_books": ["pinnacle", "bookmaker"],
        "min_edge_percentage": 2.5,
    },
    "nested": {
        "deep": {
            "value": 42
        }
    },
}


@pytest.fixture
def config_file(tmp_path):
    """Write a temporary config.yaml and return the path."""
    path = tmp_path / "config.yaml"
    path.write_text(yaml.dump(SAMPLE_CONFIG))
    return str(path)


@pytest.fixture
def config(config_file):
    return Config(config_path=config_file)


class TestConfigLoading:
    def test_loads_without_error(self, config):
        assert config is not None

    def test_loads_default_config_file(self):
        # The default config.yaml ships with the package; loading it should succeed
        default = Config()
        assert default._config is not None

    def test_invalid_path_raises(self):
        with pytest.raises(FileNotFoundError):
            Config(config_path="/nonexistent/path/config.yaml")


class TestConfigGet:
    def test_top_level_key(self, config):
        section = config.get("odds_api")
        assert isinstance(section, dict)

    def test_nested_dot_notation(self, config):
        assert config.get("odds_api.api_key") == "test-api-key"

    def test_deeply_nested_key(self, config):
        assert config.get("nested.deep.value") == 42

    def test_missing_key_returns_default(self, config):
        assert config.get("does.not.exist") is None

    def test_missing_key_custom_default(self, config):
        assert config.get("does.not.exist", "fallback") == "fallback"

    def test_missing_intermediate_key(self, config):
        assert config.get("odds_api.missing_key") is None


class TestConfigSubscriptAccess:
    def test_subscript_returns_section(self, config):
        section = config["odds_api"]
        assert isinstance(section, dict)
        assert section["api_key"] == "test-api-key"

    def test_missing_subscript_returns_none(self, config):
        assert config["nonexistent"] is None


class TestConfigProperties:
    def test_odds_api_key(self, config):
        assert config.odds_api_key == "test-api-key"

    def test_odds_api_base_url(self, config):
        assert config.odds_api_base_url == "https://api.the-odds-api.com/v4"

    def test_sharp_books(self, config):
        assert config.sharp_books == ["pinnacle", "bookmaker"]

    def test_min_edge_percentage(self, config):
        assert config.min_edge_percentage == pytest.approx(2.5)

    def test_min_edge_percentage_default(self, tmp_path):
        # Config without ev_calculation section should fall back to default
        path = tmp_path / "minimal.yaml"
        path.write_text(yaml.dump({"odds_api": {"api_key": "x"}}))
        cfg = Config(config_path=str(path))
        assert cfg.min_edge_percentage == pytest.approx(2.0)

    def test_sharp_books_default_empty_list(self, tmp_path):
        path = tmp_path / "minimal.yaml"
        path.write_text(yaml.dump({"odds_api": {"api_key": "x"}}))
        cfg = Config(config_path=str(path))
        assert cfg.sharp_books == []
