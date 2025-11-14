"""
Live Odds Monitor
Real-time monitoring of odds changes and +EV opportunities.
"""

import time
import asyncio
from typing import Dict, List, Callable, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class OddsMovement:
    """Container for odds movement data."""
    event: str
    market: str
    bookmaker: str
    previous_odds: float
    current_odds: float
    movement: float
    movement_percentage: float
    timestamp: datetime


@dataclass
class Alert:
    """Container for alert data."""
    alert_type: str  # 'ev', 'line_movement', 'hedge_opportunity'
    priority: str  # 'high', 'medium', 'low'
    message: str
    data: Dict
    timestamp: datetime


class LiveOddsMonitor:
    """Monitor live odds and detect betting opportunities."""

    def __init__(
        self,
        odds_api_client,
        ev_calculator,
        hedge_calculator=None,
        refresh_interval: int = 30,
        ev_threshold: float = 3.0,
        line_movement_threshold: float = 1.5,
        odds_movement_threshold: float = 20
    ):
        """Initialize live odds monitor.

        Args:
            odds_api_client: OddsAPIClient instance
            ev_calculator: EVCalculator instance
            hedge_calculator: Optional HedgeCalculator instance
            refresh_interval: Seconds between updates
            ev_threshold: Minimum EV to alert (percentage)
            line_movement_threshold: Minimum line movement to alert (points)
            odds_movement_threshold: Minimum odds movement to alert
        """
        self.odds_client = odds_api_client
        self.ev_calculator = ev_calculator
        self.hedge_calculator = hedge_calculator
        self.refresh_interval = refresh_interval
        self.ev_threshold = ev_threshold
        self.line_movement_threshold = line_movement_threshold
        self.odds_movement_threshold = odds_movement_threshold

        # Storage
        self.current_odds = {}
        self.previous_odds = {}
        self.movements = []
        self.alerts = []

        # Callbacks
        self.alert_callbacks = []

        # Control
        self.is_running = False

    def add_alert_callback(self, callback: Callable[[Alert], None]):
        """Add callback function for alerts.

        Args:
            callback: Function to call when alert is triggered
        """
        self.alert_callbacks.append(callback)

    def _trigger_alert(self, alert: Alert):
        """Trigger alert and call callbacks.

        Args:
            alert: Alert to trigger
        """
        self.alerts.append(alert)
        logger.info(f"ALERT: {alert.message}")

        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.error(f"Error in alert callback: {e}")

    def detect_line_movement(
        self,
        event_id: str,
        market: str,
        bookmaker: str,
        previous_line: float,
        current_line: float
    ):
        """Detect significant line movement.

        Args:
            event_id: Event identifier
            market: Market type
            bookmaker: Bookmaker name
            previous_line: Previous line value
            current_line: Current line value
        """
        movement = abs(current_line - previous_line)

        if movement >= self.line_movement_threshold:
            alert = Alert(
                alert_type='line_movement',
                priority='medium',
                message=f"Line moved {movement} points on {event_id} - {market} ({bookmaker})",
                data={
                    'event': event_id,
                    'market': market,
                    'bookmaker': bookmaker,
                    'previous_line': previous_line,
                    'current_line': current_line,
                    'movement': movement
                },
                timestamp=datetime.now()
            )
            self._trigger_alert(alert)

            # Store movement
            self.movements.append(OddsMovement(
                event=event_id,
                market=market,
                bookmaker=bookmaker,
                previous_odds=previous_line,
                current_odds=current_line,
                movement=movement,
                movement_percentage=0,
                timestamp=datetime.now()
            ))

    def detect_odds_movement(
        self,
        event_id: str,
        market: str,
        bookmaker: str,
        previous_odds: float,
        current_odds: float
    ):
        """Detect significant odds movement.

        Args:
            event_id: Event identifier
            market: Market type
            bookmaker: Bookmaker name
            previous_odds: Previous American odds
            current_odds: Current American odds
        """
        movement = abs(current_odds - previous_odds)

        if movement >= self.odds_movement_threshold:
            alert = Alert(
                alert_type='odds_movement',
                priority='medium',
                message=f"Odds moved {movement} on {event_id} - {market} ({bookmaker})",
                data={
                    'event': event_id,
                    'market': market,
                    'bookmaker': bookmaker,
                    'previous_odds': previous_odds,
                    'current_odds': current_odds,
                    'movement': movement
                },
                timestamp=datetime.now()
            )
            self._trigger_alert(alert)

    def detect_ev_opportunity(
        self,
        event_id: str,
        market: str,
        ev_result
    ):
        """Detect +EV betting opportunity.

        Args:
            event_id: Event identifier
            market: Market type
            ev_result: EVResult from calculator
        """
        if ev_result.ev_percentage >= self.ev_threshold:
            # Determine priority
            if ev_result.ev_percentage >= 5.0:
                priority = 'high'
            elif ev_result.ev_percentage >= 3.0:
                priority = 'medium'
            else:
                priority = 'low'

            alert = Alert(
                alert_type='ev',
                priority=priority,
                message=f"+{ev_result.ev_percentage:.2f}% EV on {event_id} - {market} @ {ev_result.bookmaker}",
                data={
                    'event': event_id,
                    'market': market,
                    'bookmaker': ev_result.bookmaker,
                    'odds': ev_result.odds,
                    'ev_percentage': ev_result.ev_percentage,
                    'true_probability': ev_result.true_probability,
                    'kelly_fraction': ev_result.kelly_fraction
                },
                timestamp=datetime.now()
            )
            self._trigger_alert(alert)

    def detect_hedge_opportunity(
        self,
        event_id: str,
        original_bet: float,
        original_odds: float,
        current_odds: float
    ):
        """Detect hedge opportunity.

        Args:
            event_id: Event identifier
            original_bet: Original bet amount
            original_odds: Original odds
            current_odds: Current odds for hedge
        """
        if not self.hedge_calculator:
            return

        hedge = self.hedge_calculator.calculate_full_hedge(
            original_bet,
            original_odds,
            current_odds
        )

        if hedge.recommended:
            alert = Alert(
                alert_type='hedge_opportunity',
                priority='high',
                message=f"Hedge opportunity: ${hedge.guaranteed_profit:.2f} profit ({hedge.profit_percentage:.1f}%) on {event_id}",
                data={
                    'event': event_id,
                    'original_bet': original_bet,
                    'original_odds': original_odds,
                    'hedge_odds': current_odds,
                    'hedge_amount': hedge.hedge_amount,
                    'guaranteed_profit': hedge.guaranteed_profit,
                    'profit_percentage': hedge.profit_percentage
                },
                timestamp=datetime.now()
            )
            self._trigger_alert(alert)

    async def monitor_sport(self, sport: str, bookmakers: Optional[str] = None):
        """Monitor odds for a specific sport.

        Args:
            sport: Sport key
            bookmakers: Optional comma-separated bookmakers
        """
        logger.info(f"Monitoring {sport}...")

        try:
            # Fetch current odds
            odds_data = self.odds_client.get_odds(
                sport=sport,
                bookmakers=bookmakers
            )

            # Process each event
            for event in odds_data:
                event_id = event.get('id')

                # Process bookmakers
                for bookmaker_data in event.get('bookmakers', []):
                    bookmaker = bookmaker_data.get('key')

                    # Process markets
                    for market in bookmaker_data.get('markets', []):
                        market_key = market.get('key')

                        # Process outcomes
                        for outcome in market.get('outcomes', []):
                            outcome_name = outcome.get('name')
                            current_price = outcome.get('price')  # Decimal odds
                            current_line = outcome.get('point')

                            # Convert to American odds
                            if current_price >= 2.0:
                                american_odds = (current_price - 1) * 100
                            else:
                                american_odds = -100 / (current_price - 1)

                            # Create key for tracking
                            key = f"{event_id}:{market_key}:{bookmaker}:{outcome_name}"

                            # Check for movements
                            if key in self.current_odds:
                                previous = self.current_odds[key]

                                # Check odds movement
                                self.detect_odds_movement(
                                    event_id,
                                    f"{market_key}:{outcome_name}",
                                    bookmaker,
                                    previous.get('odds', american_odds),
                                    american_odds
                                )

                                # Check line movement
                                if current_line and previous.get('line'):
                                    self.detect_line_movement(
                                        event_id,
                                        f"{market_key}:{outcome_name}",
                                        bookmaker,
                                        previous['line'],
                                        current_line
                                    )

                            # Update current odds
                            self.current_odds[key] = {
                                'odds': american_odds,
                                'line': current_line,
                                'timestamp': datetime.now()
                            }

        except Exception as e:
            logger.error(f"Error monitoring {sport}: {e}")

    async def monitor_loop(self, sports: List[str], bookmakers: Optional[str] = None):
        """Main monitoring loop.

        Args:
            sports: List of sports to monitor
            bookmakers: Optional bookmakers to focus on
        """
        self.is_running = True
        logger.info(f"Starting monitoring loop for {sports}")

        while self.is_running:
            try:
                # Monitor each sport
                for sport in sports:
                    await self.monitor_sport(sport, bookmakers)

                # Wait before next refresh
                await asyncio.sleep(self.refresh_interval)

            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(5)  # Brief pause on error

    def start_monitoring(
        self,
        sports: List[str],
        bookmakers: Optional[str] = None
    ):
        """Start monitoring in async loop.

        Args:
            sports: List of sports to monitor
            bookmakers: Optional bookmakers
        """
        asyncio.run(self.monitor_loop(sports, bookmakers))

    def stop_monitoring(self):
        """Stop monitoring loop."""
        self.is_running = False
        logger.info("Monitoring stopped")

    def get_recent_alerts(self, minutes: int = 60, alert_type: Optional[str] = None) -> List[Alert]:
        """Get recent alerts.

        Args:
            minutes: Number of minutes to look back
            alert_type: Optional filter by alert type

        Returns:
            List of recent alerts
        """
        cutoff = datetime.now() - timedelta(minutes=minutes)
        recent = [a for a in self.alerts if a.timestamp >= cutoff]

        if alert_type:
            recent = [a for a in recent if a.alert_type == alert_type]

        return sorted(recent, key=lambda a: a.timestamp, reverse=True)

    def get_recent_movements(self, minutes: int = 60) -> List[OddsMovement]:
        """Get recent odds movements.

        Args:
            minutes: Number of minutes to look back

        Returns:
            List of recent movements
        """
        cutoff = datetime.now() - timedelta(minutes=minutes)
        return [m for m in self.movements if m.timestamp >= cutoff]

    def clear_old_data(self, hours: int = 24):
        """Clear old alerts and movements.

        Args:
            hours: Hours of data to keep
        """
        cutoff = datetime.now() - timedelta(hours=hours)

        self.alerts = [a for a in self.alerts if a.timestamp >= cutoff]
        self.movements = [m for m in self.movements if m.timestamp >= cutoff]

        logger.info(f"Cleared data older than {hours} hours")


def console_alert_handler(alert: Alert):
    """Simple console alert handler.

    Args:
        alert: Alert to display
    """
    print(f"\n{'='*60}")
    print(f"[{alert.priority.upper()}] {alert.alert_type.upper()}")
    print(f"{alert.message}")
    print(f"Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
