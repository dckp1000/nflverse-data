"""
The Odds API Client
Integrates with The Odds API to fetch real-time sports betting odds.
"""

import time
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class OddsAPIClient:
    """Client for The Odds API."""

    def __init__(self, api_key: str, base_url: str = "https://api.the-odds-api.com/v4"):
        """Initialize Odds API client.

        Args:
            api_key: The Odds API key
            base_url: Base URL for The Odds API
        """
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'BettingAnalyticsStack/1.0'
        })

        # Rate limiting
        self.requests_remaining = None
        self.requests_used = None
        self.last_request_time = None

    def _make_request(self, endpoint: str, params: Dict = None) -> Dict:
        """Make API request with rate limiting and error handling.

        Args:
            endpoint: API endpoint
            params: Query parameters

        Returns:
            API response data
        """
        if params is None:
            params = {}

        params['apiKey'] = self.api_key

        url = f"{self.base_url}/{endpoint}"

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()

            # Track rate limits
            self.requests_remaining = response.headers.get('x-requests-remaining')
            self.requests_used = response.headers.get('x-requests-used')
            self.last_request_time = datetime.now()

            if self.requests_remaining:
                logger.info(f"API requests remaining: {self.requests_remaining}")

            return response.json()

        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error: {e}")
            logger.error(f"Response: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise

    def get_sports(self) -> List[Dict]:
        """Get list of available sports.

        Returns:
            List of sports with their details
        """
        return self._make_request('sports')

    def get_odds(
        self,
        sport: str,
        regions: str = 'us',
        markets: str = 'h2h,spreads,totals',
        odds_format: str = 'american',
        bookmakers: Optional[str] = None
    ) -> Dict:
        """Get current odds for a sport.

        Args:
            sport: Sport key (e.g., 'americanfootball_nfl')
            regions: Comma-separated regions (e.g., 'us,us2,eu')
            markets: Comma-separated markets (e.g., 'h2h,spreads,totals')
            odds_format: Format for odds ('american', 'decimal', 'fractional')
            bookmakers: Optional comma-separated list of bookmakers

        Returns:
            Odds data for all events
        """
        params = {
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format,
        }

        if bookmakers:
            params['bookmakers'] = bookmakers

        endpoint = f"sports/{sport}/odds"
        return self._make_request(endpoint, params)

    def get_event_odds(
        self,
        sport: str,
        event_id: str,
        regions: str = 'us',
        markets: str = 'h2h,spreads,totals',
        odds_format: str = 'american',
        bookmakers: Optional[str] = None
    ) -> Dict:
        """Get odds for a specific event.

        Args:
            sport: Sport key
            event_id: Event ID
            regions: Comma-separated regions
            markets: Comma-separated markets
            odds_format: Format for odds
            bookmakers: Optional comma-separated list of bookmakers

        Returns:
            Odds data for the event
        """
        params = {
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format,
        }

        if bookmakers:
            params['bookmakers'] = bookmakers

        endpoint = f"sports/{sport}/events/{event_id}/odds"
        return self._make_request(endpoint, params)

    def get_historical_odds(
        self,
        sport: str,
        regions: str = 'us',
        markets: str = 'h2h',
        date: Optional[str] = None,
        odds_format: str = 'american'
    ) -> Dict:
        """Get historical odds (requires premium subscription).

        Args:
            sport: Sport key
            regions: Comma-separated regions
            markets: Comma-separated markets
            date: ISO 8601 date string
            odds_format: Format for odds

        Returns:
            Historical odds data
        """
        params = {
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format,
        }

        if date:
            params['date'] = date

        endpoint = f"historical/sports/{sport}/odds"
        return self._make_request(endpoint, params)

    def get_scores(self, sport: str, days_from: int = 3) -> List[Dict]:
        """Get scores for recent and upcoming events.

        Args:
            sport: Sport key
            days_from: Number of days from today to include

        Returns:
            List of events with scores
        """
        params = {'daysFrom': days_from}
        endpoint = f"sports/{sport}/scores"
        return self._make_request(endpoint, params)

    def get_usage(self) -> Dict:
        """Get API usage statistics.

        Returns:
            Usage statistics including requests remaining
        """
        return {
            'requests_remaining': self.requests_remaining,
            'requests_used': self.requests_used,
            'last_request_time': self.last_request_time
        }

    def get_player_props(
        self,
        sport: str,
        regions: str = 'us',
        markets: str = 'player_points,player_rebounds,player_assists',
        odds_format: str = 'american',
        event_id: Optional[str] = None
    ) -> Dict:
        """Get player prop odds.

        Args:
            sport: Sport key
            regions: Comma-separated regions
            markets: Player prop markets
            odds_format: Format for odds
            event_id: Optional specific event ID

        Returns:
            Player prop odds data
        """
        params = {
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format,
        }

        if event_id:
            endpoint = f"sports/{sport}/events/{event_id}/odds"
        else:
            endpoint = f"sports/{sport}/odds"

        return self._make_request(endpoint, params)

    def get_alternate_lines(
        self,
        sport: str,
        event_id: str,
        regions: str = 'us',
        markets: str = 'alternate_spreads,alternate_totals',
        odds_format: str = 'american'
    ) -> Dict:
        """Get alternate lines for an event.

        Args:
            sport: Sport key
            event_id: Event ID
            regions: Comma-separated regions
            markets: Alternate line markets
            odds_format: Format for odds

        Returns:
            Alternate line odds data
        """
        params = {
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format,
        }

        endpoint = f"sports/{sport}/events/{event_id}/odds"
        return self._make_request(endpoint, params)


class OddsCache:
    """Simple in-memory cache for odds data."""

    def __init__(self, ttl: int = 300):
        """Initialize cache.

        Args:
            ttl: Time to live in seconds (default: 5 minutes)
        """
        self.ttl = ttl
        self._cache = {}

    def get(self, key: str) -> Optional[Any]:
        """Get item from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if expired/not found
        """
        if key in self._cache:
            value, timestamp = self._cache[key]
            if datetime.now() - timestamp < timedelta(seconds=self.ttl):
                return value
            else:
                del self._cache[key]
        return None

    def set(self, key: str, value: Any):
        """Set item in cache.

        Args:
            key: Cache key
            value: Value to cache
        """
        self._cache[key] = (value, datetime.now())

    def clear(self):
        """Clear all cache."""
        self._cache = {}

    def remove(self, key: str):
        """Remove item from cache.

        Args:
            key: Cache key
        """
        if key in self._cache:
            del self._cache[key]
