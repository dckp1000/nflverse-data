"""Tests for CorrelationAnalyzer."""

import pytest
import numpy as np
from pytest import approx
from betting_analytics.models.correlation_analyzer import CorrelationAnalyzer, CorrelationResult


class TestCalculateCorrelation:
    def test_perfect_positive_correlation(self, correlation_analyzer):
        data = [True, False, True, False, True] * 30  # 150 samples
        result = correlation_analyzer.calculate_correlation(data, data)
        assert result.correlation == approx(1.0, abs=1e-9)
        assert result.correlation_strength == "strong"

    def test_perfect_negative_correlation(self, correlation_analyzer):
        a = [True, False, True, False, True] * 30
        b = [not x for x in a]
        result = correlation_analyzer.calculate_correlation(a, b)
        assert result.correlation == approx(-1.0, abs=1e-9)
        assert result.correlation_strength == "strong"

    def test_zero_correlation_independent_series(self, correlation_analyzer):
        np.random.seed(42)
        n = 200
        a = np.random.randint(0, 2, n).tolist()
        b = np.random.randint(0, 2, n).tolist()
        result = correlation_analyzer.calculate_correlation(a, b)
        # With large independent samples, correlation should be close to 0
        assert abs(result.correlation) < 0.2

    def test_mismatched_lengths_raises(self, correlation_analyzer):
        with pytest.raises(ValueError, match="same length"):
            correlation_analyzer.calculate_correlation([True, False], [True])

    def test_sample_size_recorded(self, correlation_analyzer):
        data = [True, False] * 50  # 100 samples
        result = correlation_analyzer.calculate_correlation(data, data)
        assert result.sample_size == 100

    def test_significance_requires_min_sample_size(self):
        # With a small sample, is_significant should be False even for perfect correlation
        analyzer = CorrelationAnalyzer(min_sample_size=200)
        data = [True, False] * 5  # only 10 samples
        result = analyzer.calculate_correlation(data, data)
        assert result.is_significant is False

    def test_p_value_low_for_perfect_correlation(self, correlation_analyzer):
        data = [True, False, True, True, False] * 40  # 200 samples
        result = correlation_analyzer.calculate_correlation(data, data)
        assert result.p_value < 0.05


class TestCorrelationStrength:
    @pytest.mark.parametrize("corr,expected_strength", [
        (0.8, "strong"),
        (-0.75, "strong"),
        (0.5, "moderate"),
        (-0.45, "moderate"),
        (0.25, "weak"),
        (-0.25, "weak"),
        (0.1, "none"),
        (0.0, "none"),
    ])
    def test_strength_labels(self, corr, expected_strength):
        analyzer = CorrelationAnalyzer()
        assert analyzer._get_strength(corr) == expected_strength


class TestGetKnownCorrelation:
    def test_nfl_pair_exists(self, correlation_analyzer):
        corr = correlation_analyzer.get_known_correlation("team_win", "team_cover_spread", "nfl")
        assert corr is not None
        assert corr == approx(0.85)

    def test_nba_pair_exists(self, correlation_analyzer):
        corr = correlation_analyzer.get_known_correlation("team_win", "team_cover_spread", "nba")
        assert corr is not None
        assert corr == approx(0.88)

    def test_unknown_pair_returns_none(self, correlation_analyzer):
        corr = correlation_analyzer.get_known_correlation("unknown_a", "unknown_b", "nfl")
        assert corr is None

    def test_bidirectional_lookup(self, correlation_analyzer):
        # Both orderings of a pair should return the same correlation
        fwd = correlation_analyzer.get_known_correlation("team_win", "team_total_over", "nfl")
        rev = correlation_analyzer.get_known_correlation("team_total_over", "team_win", "nfl")
        assert fwd == rev

    def test_negative_correlation_pair(self, correlation_analyzer):
        corr = correlation_analyzer.get_known_correlation("team_a_win", "team_b_win", "nfl")
        assert corr == approx(-1.0)


class TestAdjustParlayProbability:
    def test_positive_correlation_increases_probability(self, correlation_analyzer):
        base = 0.25
        adjusted = correlation_analyzer.adjust_parlay_probability(base, correlation=0.5)
        assert adjusted > base

    def test_negative_correlation_decreases_probability(self, correlation_analyzer):
        base = 0.25
        adjusted = correlation_analyzer.adjust_parlay_probability(base, correlation=-0.5)
        assert adjusted < base

    def test_zero_correlation_unchanged(self, correlation_analyzer):
        base = 0.25
        adjusted = correlation_analyzer.adjust_parlay_probability(base, correlation=0.0)
        assert adjusted == approx(base)

    def test_result_clamped_above_zero(self, correlation_analyzer):
        # Even with strong negative correlation, prob can't go below 0
        adjusted = correlation_analyzer.adjust_parlay_probability(0.01, correlation=-1.0)
        assert adjusted >= 0.0

    def test_result_clamped_below_one(self, correlation_analyzer):
        adjusted = correlation_analyzer.adjust_parlay_probability(0.99, correlation=1.0)
        assert adjusted <= 1.0


class TestCalculateSGPTrueOdds:
    def test_requires_at_least_two_legs(self, correlation_analyzer):
        result = correlation_analyzer.calculate_sgp_true_odds([{"outcome": "team_win", "probability": 0.5}])
        assert "error" in result

    def test_two_legs_returns_adjusted_probability(self, correlation_analyzer):
        legs = [
            {"outcome": "team_win", "probability": 0.55},
            {"outcome": "team_cover_spread", "probability": 0.55},
        ]
        result = correlation_analyzer.calculate_sgp_true_odds(legs, sport="nfl")
        assert "adjusted_probability" in result
        assert 0 < result["adjusted_probability"] < 1

    def test_independent_probability_is_product(self, correlation_analyzer):
        legs = [
            {"outcome": "team_win", "probability": 0.6},
            {"outcome": "team_cover_spread", "probability": 0.5},
        ]
        result = correlation_analyzer.calculate_sgp_true_odds(legs, sport="nfl")
        assert result["independent_probability"] == approx(0.6 * 0.5)

    def test_positive_correlation_raises_probability(self, correlation_analyzer):
        # team_win + team_cover_spread are positively correlated (0.85)
        legs = [
            {"outcome": "team_win", "probability": 0.55},
            {"outcome": "team_cover_spread", "probability": 0.55},
        ]
        result = correlation_analyzer.calculate_sgp_true_odds(legs, sport="nfl")
        assert result["adjusted_probability"] > result["independent_probability"]

    def test_correlation_count_tracked(self, correlation_analyzer):
        legs = [
            {"outcome": "team_win", "probability": 0.55},
            {"outcome": "team_cover_spread", "probability": 0.55},
        ]
        result = correlation_analyzer.calculate_sgp_true_odds(legs, sport="nfl")
        assert result["correlation_count"] >= 1


class TestEstimateSGPMarkup:
    def test_two_legs_base_markup(self, correlation_analyzer):
        markup = correlation_analyzer.estimate_sportsbook_sgp_markup(2, 0.0)
        # base 5% + no correlation markup + 0 extra legs = 5%
        assert markup == approx(0.05)

    def test_more_legs_increases_markup(self, correlation_analyzer):
        markup_2 = correlation_analyzer.estimate_sportsbook_sgp_markup(2, 0.0)
        markup_4 = correlation_analyzer.estimate_sportsbook_sgp_markup(4, 0.0)
        assert markup_4 > markup_2

    def test_higher_correlation_increases_markup(self, correlation_analyzer):
        markup_low = correlation_analyzer.estimate_sportsbook_sgp_markup(3, 0.1)
        markup_high = correlation_analyzer.estimate_sportsbook_sgp_markup(3, 0.8)
        assert markup_high > markup_low

    def test_markup_capped_at_30_percent(self, correlation_analyzer):
        markup = correlation_analyzer.estimate_sportsbook_sgp_markup(20, 1.0)
        assert markup <= 0.30


class TestSuggestCorrelatedLegs:
    def test_returns_list(self, correlation_analyzer):
        suggestions = correlation_analyzer.suggest_correlated_legs("team_win", sport="nfl")
        assert isinstance(suggestions, list)

    def test_positive_only_filter(self, correlation_analyzer):
        suggestions = correlation_analyzer.suggest_correlated_legs("team_win", sport="nfl", positive_only=True)
        for s in suggestions:
            assert s["correlation"] > 0

    def test_sorted_by_correlation_desc(self, correlation_analyzer):
        suggestions = correlation_analyzer.suggest_correlated_legs("team_win", sport="nfl")
        if len(suggestions) > 1:
            correlations = [abs(s["correlation"]) for s in suggestions]
            assert correlations == sorted(correlations, reverse=True)

    def test_unknown_base_leg_returns_empty(self, correlation_analyzer):
        suggestions = correlation_analyzer.suggest_correlated_legs("totally_unknown_market", sport="nfl")
        assert suggestions == []
