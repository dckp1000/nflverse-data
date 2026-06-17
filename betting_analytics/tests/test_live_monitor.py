"""Tests for LiveOddsMonitor."""

import pytest
from unittest.mock import MagicMock
from datetime import datetime, timedelta
from betting_analytics.utils.live_monitor import (
    LiveOddsMonitor,
    Alert,
    OddsMovement,
    console_alert_handler,
)
from betting_analytics.calculators.hedge_calculator import HedgeCalculator


@pytest.fixture
def mock_odds_client():
    return MagicMock()


@pytest.fixture
def mock_ev_calculator():
    return MagicMock()


@pytest.fixture
def monitor(mock_odds_client, mock_ev_calculator):
    return LiveOddsMonitor(
        odds_api_client=mock_odds_client,
        ev_calculator=mock_ev_calculator,
        hedge_calculator=HedgeCalculator(min_profit_percentage=5.0),
        refresh_interval=1,
        ev_threshold=3.0,
        line_movement_threshold=1.5,
        odds_movement_threshold=20,
    )


class TestInitialization:
    def test_stores_dependencies(self, monitor, mock_odds_client, mock_ev_calculator):
        assert monitor.odds_client is mock_odds_client
        assert monitor.ev_calculator is mock_ev_calculator

    def test_starts_not_running(self, monitor):
        assert monitor.is_running is False

    def test_starts_with_empty_storage(self, monitor):
        assert monitor.current_odds == {}
        assert monitor.previous_odds == {}
        assert monitor.movements == []
        assert monitor.alerts == []
        assert monitor.alert_callbacks == []


class TestAlertCallbacks:
    def test_add_alert_callback(self, monitor):
        callback = MagicMock()
        monitor.add_alert_callback(callback)
        assert callback in monitor.alert_callbacks

    def test_trigger_alert_calls_callback(self, monitor):
        callback = MagicMock()
        monitor.add_alert_callback(callback)

        alert = Alert(
            alert_type="ev",
            priority="high",
            message="test alert",
            data={},
            timestamp=datetime.now(),
        )
        monitor._trigger_alert(alert)

        callback.assert_called_once_with(alert)

    def test_trigger_alert_appends_to_alerts(self, monitor):
        alert = Alert("ev", "high", "msg", {}, datetime.now())
        monitor._trigger_alert(alert)
        assert alert in monitor.alerts

    def test_trigger_alert_swallows_callback_exception(self, monitor):
        failing_callback = MagicMock(side_effect=RuntimeError("boom"))
        monitor.add_alert_callback(failing_callback)

        alert = Alert("ev", "high", "msg", {}, datetime.now())
        # Should not raise even though the callback fails
        monitor._trigger_alert(alert)
        assert alert in monitor.alerts

    def test_multiple_callbacks_all_called(self, monitor):
        cb1, cb2 = MagicMock(), MagicMock()
        monitor.add_alert_callback(cb1)
        monitor.add_alert_callback(cb2)

        alert = Alert("ev", "high", "msg", {}, datetime.now())
        monitor._trigger_alert(alert)

        cb1.assert_called_once()
        cb2.assert_called_once()


class TestDetectLineMovement:
    def test_triggers_alert_above_threshold(self, monitor):
        monitor.detect_line_movement("event1", "spreads", "dk", 3.0, 5.0)
        assert len(monitor.alerts) == 1
        assert monitor.alerts[0].alert_type == "line_movement"

    def test_no_alert_below_threshold(self, monitor):
        monitor.detect_line_movement("event1", "spreads", "dk", 3.0, 3.5)
        assert len(monitor.alerts) == 0

    def test_records_movement_on_trigger(self, monitor):
        monitor.detect_line_movement("event1", "spreads", "dk", 3.0, 5.0)
        assert len(monitor.movements) == 1
        assert isinstance(monitor.movements[0], OddsMovement)

    def test_no_movement_recorded_below_threshold(self, monitor):
        monitor.detect_line_movement("event1", "spreads", "dk", 3.0, 3.5)
        assert len(monitor.movements) == 0

    def test_movement_value_is_absolute(self, monitor):
        monitor.detect_line_movement("event1", "spreads", "dk", 5.0, 3.0)
        assert len(monitor.alerts) == 1
        assert monitor.alerts[0].data["movement"] == 2.0

    def test_exactly_at_threshold_triggers(self, monitor):
        # threshold is 1.5, movement of exactly 1.5 should trigger (>=)
        monitor.detect_line_movement("event1", "spreads", "dk", 3.0, 4.5)
        assert len(monitor.alerts) == 1


class TestDetectOddsMovement:
    def test_triggers_alert_above_threshold(self, monitor):
        monitor.detect_odds_movement("event1", "h2h", "dk", -110, -150)
        assert len(monitor.alerts) == 1
        assert monitor.alerts[0].alert_type == "odds_movement"

    def test_no_alert_below_threshold(self, monitor):
        monitor.detect_odds_movement("event1", "h2h", "dk", -110, -115)
        assert len(monitor.alerts) == 0

    def test_alert_priority_is_medium(self, monitor):
        monitor.detect_odds_movement("event1", "h2h", "dk", -110, -150)
        assert monitor.alerts[0].priority == "medium"


class TestDetectEVOpportunity:
    def _ev_result(self, ev_percentage, bookmaker="dk"):
        result = MagicMock()
        result.ev_percentage = ev_percentage
        result.bookmaker = bookmaker
        result.odds = -110
        result.true_probability = 0.55
        result.kelly_fraction = 0.02
        return result

    def test_no_alert_below_threshold(self, monitor):
        monitor.detect_ev_opportunity("event1", "h2h", self._ev_result(2.0))
        assert len(monitor.alerts) == 0

    def test_alert_at_threshold(self, monitor):
        monitor.detect_ev_opportunity("event1", "h2h", self._ev_result(3.0))
        assert len(monitor.alerts) == 1

    def test_high_priority_above_5_percent(self, monitor):
        monitor.detect_ev_opportunity("event1", "h2h", self._ev_result(6.0))
        assert monitor.alerts[0].priority == "high"

    def test_medium_priority_between_3_and_5(self, monitor):
        monitor.detect_ev_opportunity("event1", "h2h", self._ev_result(4.0))
        assert monitor.alerts[0].priority == "medium"

    def test_low_priority_below_3_with_custom_threshold(self):
        monitor = LiveOddsMonitor(
            odds_api_client=MagicMock(),
            ev_calculator=MagicMock(),
            ev_threshold=1.0,
        )
        monitor.detect_ev_opportunity("event1", "h2h", self._ev_result(1.5))
        assert monitor.alerts[0].priority == "low"


class TestDetectHedgeOpportunity:
    def test_no_hedge_calculator_returns_silently(self):
        monitor = LiveOddsMonitor(
            odds_api_client=MagicMock(),
            ev_calculator=MagicMock(),
            hedge_calculator=None,
        )
        monitor.detect_hedge_opportunity("event1", 100, +200, -150)
        assert len(monitor.alerts) == 0

    def test_recommended_hedge_triggers_alert(self, monitor):
        # +300 -> -120 should be a strongly recommended hedge (min_profit=5%)
        monitor.detect_hedge_opportunity("event1", 100, +300, -120)
        assert len(monitor.alerts) == 1
        assert monitor.alerts[0].alert_type == "hedge_opportunity"

    def test_unrecommended_hedge_no_alert(self, monitor):
        # Equal odds hedge of itself nets ~0 profit, below 5% threshold
        monitor.detect_hedge_opportunity("event1", 100, +100, +100)
        assert len(monitor.alerts) == 0


class TestGetRecentAlerts:
    def test_filters_by_time_window(self, monitor):
        old_alert = Alert("ev", "high", "old", {}, datetime.now() - timedelta(minutes=120))
        new_alert = Alert("ev", "high", "new", {}, datetime.now())
        monitor.alerts = [old_alert, new_alert]

        recent = monitor.get_recent_alerts(minutes=60)
        assert new_alert in recent
        assert old_alert not in recent

    def test_filters_by_alert_type(self, monitor):
        ev_alert = Alert("ev", "high", "ev alert", {}, datetime.now())
        hedge_alert = Alert("hedge_opportunity", "high", "hedge alert", {}, datetime.now())
        monitor.alerts = [ev_alert, hedge_alert]

        recent = monitor.get_recent_alerts(minutes=60, alert_type="ev")
        assert recent == [ev_alert]

    def test_sorted_newest_first(self, monitor):
        a1 = Alert("ev", "high", "a1", {}, datetime.now() - timedelta(minutes=5))
        a2 = Alert("ev", "high", "a2", {}, datetime.now())
        monitor.alerts = [a1, a2]

        recent = monitor.get_recent_alerts(minutes=60)
        assert recent[0] == a2
        assert recent[1] == a1

    def test_empty_when_no_alerts(self, monitor):
        assert monitor.get_recent_alerts() == []


class TestGetRecentMovements:
    def test_filters_by_time_window(self, monitor):
        old = OddsMovement("e1", "h2h", "dk", -110, -120, 10, 0, datetime.now() - timedelta(minutes=120))
        new = OddsMovement("e1", "h2h", "dk", -110, -120, 10, 0, datetime.now())
        monitor.movements = [old, new]

        recent = monitor.get_recent_movements(minutes=60)
        assert new in recent
        assert old not in recent


class TestClearOldData:
    def test_removes_old_alerts_and_movements(self, monitor):
        old_alert = Alert("ev", "high", "old", {}, datetime.now() - timedelta(hours=48))
        new_alert = Alert("ev", "high", "new", {}, datetime.now())
        monitor.alerts = [old_alert, new_alert]

        old_move = OddsMovement("e1", "h2h", "dk", -110, -120, 10, 0, datetime.now() - timedelta(hours=48))
        new_move = OddsMovement("e1", "h2h", "dk", -110, -120, 10, 0, datetime.now())
        monitor.movements = [old_move, new_move]

        monitor.clear_old_data(hours=24)

        assert monitor.alerts == [new_alert]
        assert monitor.movements == [new_move]


class TestStopMonitoring:
    def test_sets_is_running_false(self, monitor):
        monitor.is_running = True
        monitor.stop_monitoring()
        assert monitor.is_running is False


class TestMonitorSport:
    @pytest.mark.asyncio
    async def test_processes_odds_and_stores_current_odds(self, monitor, mock_odds_client):
        mock_odds_client.get_odds.return_value = [
            {
                "id": "event1",
                "bookmakers": [
                    {
                        "key": "draftkings",
                        "markets": [
                            {
                                "key": "h2h",
                                "outcomes": [
                                    {"name": "home", "price": 2.0, "point": None}
                                ],
                            }
                        ],
                    }
                ],
            }
        ]

        await monitor.monitor_sport("americanfootball_nfl")

        key = "event1:h2h:draftkings:home"
        assert key in monitor.current_odds
        assert monitor.current_odds[key]["odds"] == 100.0  # decimal 2.0 -> American +100

    @pytest.mark.asyncio
    async def test_detects_odds_movement_between_calls(self, monitor, mock_odds_client):
        def make_response(price):
            return [
                {
                    "id": "event1",
                    "bookmakers": [
                        {
                            "key": "draftkings",
                            "markets": [
                                {
                                    "key": "h2h",
                                    "outcomes": [{"name": "home", "price": price, "point": None}],
                                }
                            ],
                        }
                    ],
                }
            ]

        mock_odds_client.get_odds.return_value = make_response(2.0)  # +100
        await monitor.monitor_sport("americanfootball_nfl")

        mock_odds_client.get_odds.return_value = make_response(3.5)  # +250, big swing
        await monitor.monitor_sport("americanfootball_nfl")

        movement_alerts = [a for a in monitor.alerts if a.alert_type == "odds_movement"]
        assert len(movement_alerts) == 1

    @pytest.mark.asyncio
    async def test_handles_client_exception_gracefully(self, monitor, mock_odds_client):
        mock_odds_client.get_odds.side_effect = RuntimeError("API down")
        # Should not raise
        await monitor.monitor_sport("americanfootball_nfl")
        assert monitor.current_odds == {}


class TestConsoleAlertHandler:
    def test_prints_alert_details(self, capsys):
        alert = Alert("ev", "high", "Great bet found", {}, datetime.now())
        console_alert_handler(alert)
        captured = capsys.readouterr()
        assert "HIGH" in captured.out
        assert "Great bet found" in captured.out
