"""Tests for OddsAPIClient and OddsCache."""

import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timedelta
from betting_analytics.api.odds_api_client import OddsAPIClient, OddsCache


class TestOddsCache:
    def test_get_returns_none_for_missing_key(self):
        cache = OddsCache(ttl=60)
        assert cache.get("missing") is None

    def test_set_and_get_returns_value(self):
        cache = OddsCache(ttl=60)
        cache.set("key1", {"data": 42})
        assert cache.get("key1") == {"data": 42}

    def test_expired_entry_returns_none(self):
        cache = OddsCache(ttl=60)
        cache.set("key1", "value")

        # Backdate the timestamp to simulate expiry
        value, _ = cache._cache["key1"]
        cache._cache["key1"] = (value, datetime.now() - timedelta(seconds=61))

        assert cache.get("key1") is None

    def test_expired_entry_is_removed_from_cache(self):
        cache = OddsCache(ttl=60)
        cache.set("key1", "value")
        value, _ = cache._cache["key1"]
        cache._cache["key1"] = (value, datetime.now() - timedelta(seconds=61))

        cache.get("key1")
        assert "key1" not in cache._cache

    def test_clear_empties_cache(self):
        cache = OddsCache(ttl=60)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.clear()
        assert cache.get("a") is None
        assert cache.get("b") is None

    def test_remove_deletes_specific_key(self):
        cache = OddsCache(ttl=60)
        cache.set("a", 1)
        cache.set("b", 2)
        cache.remove("a")
        assert cache.get("a") is None
        assert cache.get("b") == 2

    def test_remove_nonexistent_key_is_safe(self):
        cache = OddsCache(ttl=60)
        cache.remove("does_not_exist")  # should not raise

    def test_overwrite_existing_key(self):
        cache = OddsCache(ttl=60)
        cache.set("key", "original")
        cache.set("key", "updated")
        assert cache.get("key") == "updated"

    def test_fresh_entry_not_expired(self):
        cache = OddsCache(ttl=60)
        cache.set("key", "value")
        assert cache.get("key") == "value"

    def test_default_ttl_is_300_seconds(self):
        cache = OddsCache()
        assert cache.ttl == 300


class TestOddsAPIClient:
    @pytest.fixture
    def client(self):
        return OddsAPIClient(api_key="test-key-123")

    @pytest.fixture
    def mock_response(self):
        response = MagicMock()
        response.json.return_value = [{"id": "event1", "sport_key": "americanfootball_nfl"}]
        response.headers = {
            "x-requests-remaining": "499",
            "x-requests-used": "1",
        }
        return response

    def test_api_key_is_stored(self, client):
        assert client.api_key == "test-key-123"

    def test_api_key_included_in_request(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response) as mock_get:
            client.get_sports()
            _, kwargs = mock_get.call_args
            params = kwargs.get("params", {})
            assert params.get("apiKey") == "test-key-123"

    def test_get_sports_calls_correct_endpoint(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response) as mock_get:
            client.get_sports()
            url = mock_get.call_args[0][0]
            assert url.endswith("/sports")

    def test_get_odds_calls_correct_endpoint(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response) as mock_get:
            client.get_odds("americanfootball_nfl")
            url = mock_get.call_args[0][0]
            assert "americanfootball_nfl/odds" in url

    def test_rate_limits_tracked_after_request(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response):
            client.get_sports()
        assert client.requests_remaining == "499"
        assert client.requests_used == "1"

    def test_last_request_time_set(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response):
            client.get_sports()
        assert client.last_request_time is not None
        assert isinstance(client.last_request_time, datetime)

    def test_http_error_propagates(self, client):
        import requests
        error_response = MagicMock()
        error_response.text = "Unauthorized"
        http_error = requests.exceptions.HTTPError(response=error_response)
        error_response.raise_for_status.side_effect = http_error

        with patch.object(client.session, "get", return_value=error_response):
            with pytest.raises(requests.exceptions.HTTPError):
                client.get_sports()

    def test_get_usage_before_any_request(self, client):
        usage = client.get_usage()
        assert usage["requests_remaining"] is None
        assert usage["requests_used"] is None
        assert usage["last_request_time"] is None

    def test_get_usage_after_request(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response):
            client.get_sports()
        usage = client.get_usage()
        assert usage["requests_remaining"] == "499"
        assert usage["requests_used"] == "1"

    def test_bookmakers_param_included_when_provided(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response) as mock_get:
            client.get_odds("americanfootball_nfl", bookmakers="draftkings,fanduel")
            _, kwargs = mock_get.call_args
            params = kwargs.get("params", {})
            assert params.get("bookmakers") == "draftkings,fanduel"

    def test_bookmakers_param_absent_when_not_provided(self, client, mock_response):
        with patch.object(client.session, "get", return_value=mock_response) as mock_get:
            client.get_odds("americanfootball_nfl")
            _, kwargs = mock_get.call_args
            params = kwargs.get("params", {})
            assert "bookmakers" not in params

    def test_user_agent_header_set(self, client):
        assert "BettingAnalyticsStack" in client.session.headers.get("User-Agent", "")

    def test_default_base_url(self, client):
        assert client.base_url == "https://api.the-odds-api.com/v4"
