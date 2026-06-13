"""Shared fixtures for betting analytics tests."""

import pytest
from betting_analytics.calculators.ev_calculator import EVCalculator, OddsData
from betting_analytics.calculators.hedge_calculator import HedgeCalculator
from betting_analytics.models.correlation_analyzer import CorrelationAnalyzer
from betting_analytics.models.parlay_builder import ParlayBuilder, ParlayLeg


@pytest.fixture
def ev_calculator():
    return EVCalculator(sharp_books=["pinnacle", "bookmaker"], min_edge=2.0)


@pytest.fixture
def hedge_calculator():
    return HedgeCalculator(min_profit_percentage=10.0)


@pytest.fixture
def correlation_analyzer():
    return CorrelationAnalyzer()


@pytest.fixture
def parlay_builder():
    return ParlayBuilder(min_leg_ev=1.0, min_legs=2, max_legs=6)


@pytest.fixture
def sample_odds_data():
    """A simple two-bookmaker market: Pinnacle (sharp) and DraftKings (square)."""
    return [
        OddsData(bookmaker="pinnacle", odds=-110),
        OddsData(bookmaker="draftkings", odds=-105),
    ]


@pytest.fixture
def sample_legs():
    """Two +EV parlay legs with clean probability values."""
    return [
        ParlayLeg(
            bet_id="leg1",
            sport="nfl",
            event="Chiefs vs Eagles",
            outcome="team_win",
            bookmaker="draftkings",
            odds=+110,
            true_probability=0.55,
            ev_percentage=3.5,
        ),
        ParlayLeg(
            bet_id="leg2",
            sport="nfl",
            event="Chiefs vs Eagles",
            outcome="qb_passing_yards_over",
            bookmaker="fanduel",
            odds=+100,
            true_probability=0.52,
            ev_percentage=2.0,
        ),
    ]
