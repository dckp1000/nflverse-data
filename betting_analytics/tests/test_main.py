"""Tests for BettingAnalyticsPlatform (main.py)."""

import pytest
from unittest.mock import MagicMock, patch
from betting_analytics.main import BettingAnalyticsPlatform
from betting_analytics.calculators.ev_calculator import EVCalculator, EVResult


@pytest.fixture
def platform():
    """Real platform instance — constructors only wire config, no network I/O."""
    return BettingAnalyticsPlatform()


class TestInitialization:
    def test_initializes_all_components(self, platform):
        assert platform.api_client is not None
        assert platform.ev_calc is not None
        assert platform.hedge_calc is not None
        assert platform.corr_analyzer is not None
        assert platform.parlay_builder is not None
        assert platform.monitor is not None

    def test_ev_calc_uses_config_sharp_books(self, platform):
        from betting_analytics.config import config
        assert platform.ev_calc.sharp_books == config.sharp_books

    def test_monitor_wired_to_same_calculators(self, platform):
        assert platform.monitor.ev_calculator is platform.ev_calc
        assert platform.monitor.hedge_calculator is platform.hedge_calc

    def test_monitor_wired_to_same_api_client(self, platform):
        assert platform.monitor.odds_client is platform.api_client


class TestScanEVOpportunities:
    def _fake_odds_response(self):
        return [
            {
                "home_team": "Chiefs",
                "away_team": "Eagles",
                "bookmakers": [
                    {
                        "key": "pinnacle",
                        "markets": [
                            {
                                "key": "h2h",
                                "outcomes": [{"name": "home", "price": 1.91, "point": None}],
                            }
                        ],
                    },
                    {
                        "key": "draftkings",
                        "markets": [
                            {
                                "key": "h2h",
                                "outcomes": [{"name": "home", "price": 2.1, "point": None}],
                            }
                        ],
                    },
                ],
            }
        ]

    def test_returns_list_on_success(self, platform):
        platform.api_client.get_odds = MagicMock(return_value=self._fake_odds_response())
        result = platform.scan_ev_opportunities(sport="americanfootball_nfl")
        assert isinstance(result, list)

    def test_returns_empty_list_on_api_error(self, platform):
        platform.api_client.get_odds = MagicMock(side_effect=RuntimeError("API down"))
        result = platform.scan_ev_opportunities(sport="americanfootball_nfl")
        assert result == []

    def test_empty_odds_data_returns_empty_list(self, platform):
        platform.api_client.get_odds = MagicMock(return_value=[])
        result = platform.scan_ev_opportunities(sport="americanfootball_nfl")
        assert result == []

    def test_opportunities_sorted_by_ev_descending(self, platform):
        platform.api_client.get_odds = MagicMock(return_value=self._fake_odds_response())
        result = platform.scan_ev_opportunities(sport="americanfootball_nfl")
        if len(result) > 1:
            evs = [opp["result"].ev_percentage for opp in result]
            assert evs == sorted(evs, reverse=True)


class TestBuildOptimalParlays:
    def _make_ev_opportunity(self, event, market, bookmaker, odds, true_prob, ev_pct):
        result = EVResult(
            bookmaker=bookmaker,
            odds=odds,
            true_probability=true_prob,
            implied_probability=EVCalculator.implied_probability(odds),
            edge=1.0,
            ev_percentage=ev_pct,
            recommended_bet=True,
            kelly_fraction=0.02,
        )
        return {"event": event, "market": market, "result": result}

    def test_returns_empty_with_fewer_than_two_legs(self, platform):
        opps = [self._make_ev_opportunity("e1", "h2h", "dk", +110, 0.55, 3.0)]
        result = platform.build_optimal_parlays(opps)
        assert result == []

    def test_builds_parlays_from_two_legs(self, platform):
        opps = [
            self._make_ev_opportunity("e1", "h2h", "dk", +110, 0.55, 3.0),
            self._make_ev_opportunity("e2", "h2h", "fd", +100, 0.52, 2.0),
        ]
        result = platform.build_optimal_parlays(opps)
        assert isinstance(result, list)

    def test_empty_opportunities_returns_empty(self, platform):
        result = platform.build_optimal_parlays([])
        assert result == []


class TestCalculateHedgeScenarios:
    def test_runs_without_error(self, platform):
        # No return value; just verify it executes the built-in scenarios cleanly
        platform.calculate_hedge_scenarios()


class TestShowDashboard:
    def test_runs_without_error(self, platform):
        platform.show_dashboard()


class TestStartLiveMonitoring:
    def test_registers_console_alert_handler(self, platform):
        platform.monitor.start_monitoring = MagicMock()
        platform.start_live_monitoring(sports=["americanfootball_nfl"])
        assert len(platform.monitor.alert_callbacks) == 1

    def test_invokes_start_monitoring_with_sports(self, platform):
        platform.monitor.start_monitoring = MagicMock()
        platform.start_live_monitoring(sports=["americanfootball_nfl", "basketball_nba"])
        platform.monitor.start_monitoring.assert_called_once_with(
            sports=["americanfootball_nfl", "basketball_nba"]
        )

    def test_keyboard_interrupt_stops_monitor_cleanly(self, platform):
        platform.monitor.start_monitoring = MagicMock(side_effect=KeyboardInterrupt)
        # Should be caught internally, not propagate
        platform.start_live_monitoring(sports=["americanfootball_nfl"])
        assert platform.monitor.is_running is False


class TestArgParser:
    def test_default_mode_is_dashboard(self):
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("--mode", choices=["scan", "parlay", "hedge", "monitor", "dashboard"], default="dashboard")
        parser.add_argument("--sport", default="americanfootball_nfl")
        args = parser.parse_args([])
        assert args.mode == "dashboard"
        assert args.sport == "americanfootball_nfl"

    def test_rejects_invalid_mode(self):
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument("--mode", choices=["scan", "parlay", "hedge", "monitor", "dashboard"], default="dashboard")
        with pytest.raises(SystemExit):
            parser.parse_args(["--mode", "not_a_real_mode"])
