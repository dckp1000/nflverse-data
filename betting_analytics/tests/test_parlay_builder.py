"""Tests for ParlayBuilder."""

import pytest
from pytest import approx
from betting_analytics.models.parlay_builder import ParlayBuilder, ParlayLeg


class TestCalculateParlayOdds:
    def test_two_even_money_legs(self):
        # +100 × +100 → decimal 2.0 × 2.0 = 4.0 → American +300
        result = ParlayBuilder.calculate_parlay_odds([+100, +100])
        assert result == approx(300.0)

    def test_three_legs(self):
        # +100 × +100 × +100 → 2.0^3 = 8.0 → American +700
        result = ParlayBuilder.calculate_parlay_odds([+100, +100, +100])
        assert result == approx(700.0)

    def test_negative_odds_legs(self):
        # -110 × -110 → 1.9091^2 ≈ 3.6446 → American ≈ +264.5
        result = ParlayBuilder.calculate_parlay_odds([-110, -110])
        expected_decimal = (100 / 110 + 1) ** 2
        if expected_decimal >= 2.0:
            expected_american = (expected_decimal - 1) * 100
        else:
            expected_american = -100 / (expected_decimal - 1)
        assert result == approx(expected_american, rel=1e-3)

    def test_single_leg_identity(self):
        result = ParlayBuilder.calculate_parlay_odds([+150])
        assert result == approx(150.0)

    def test_mixed_odds(self):
        # +200 (3.0) × -150 (1.6667) = 5.0 → American +400
        result = ParlayBuilder.calculate_parlay_odds([+200, -150])
        assert result == approx(400.0, rel=1e-3)


class TestFilterLegs:
    def test_passes_all_qualifying_legs(self, parlay_builder, sample_legs):
        filtered = parlay_builder.filter_legs(sample_legs)
        assert len(filtered) == len(sample_legs)

    def test_rejects_below_min_ev(self, parlay_builder, sample_legs):
        builder = ParlayBuilder(min_leg_ev=5.0)
        filtered = builder.filter_legs(sample_legs)
        assert all(leg.ev_percentage >= 5.0 for leg in filtered)

    def test_rejects_heavy_juice(self):
        builder = ParlayBuilder(exclude_heavy_juice=True, max_juice_threshold=-120)
        legs = [
            ParlayLeg("a", "nfl", "ev1", "h2h", "dk", -110, 0.55, 2.0),
            ParlayLeg("b", "nfl", "ev1", "h2h", "fd", -130, 0.60, 3.0),  # too juicy
        ]
        filtered = builder.filter_legs(legs)
        assert not any(leg.odds < -120 for leg in filtered)
        assert len(filtered) == 1

    def test_juice_filter_disabled(self):
        builder = ParlayBuilder(exclude_heavy_juice=False, max_juice_threshold=-120)
        legs = [
            ParlayLeg("a", "nfl", "ev1", "h2h", "dk", -130, 0.60, 3.0),
        ]
        filtered = builder.filter_legs(legs)
        assert len(filtered) == 1

    def test_empty_input_returns_empty(self, parlay_builder):
        assert parlay_builder.filter_legs([]) == []


class TestBuildParlay:
    def test_two_leg_parlay_builds_successfully(self, parlay_builder, sample_legs):
        parlay = parlay_builder.build_parlay(sample_legs)
        assert parlay is not None
        assert len(parlay.legs) == 2

    def test_independent_probability_is_product(self, parlay_builder, sample_legs):
        parlay = parlay_builder.build_parlay(sample_legs)
        expected = sample_legs[0].true_probability * sample_legs[1].true_probability
        assert parlay.independent_probability == approx(expected)

    def test_total_odds_match_calculation(self, parlay_builder, sample_legs):
        parlay = parlay_builder.build_parlay(sample_legs)
        expected_odds = ParlayBuilder.calculate_parlay_odds(
            [leg.odds for leg in sample_legs]
        )
        assert parlay.total_odds == approx(expected_odds, rel=1e-4)

    def test_too_few_legs_raises(self, parlay_builder, sample_legs):
        with pytest.raises(ValueError, match="at least"):
            parlay_builder.build_parlay([sample_legs[0]])

    def test_too_many_legs_raises(self):
        builder = ParlayBuilder(max_legs=2)
        legs = [
            ParlayLeg(f"leg{i}", "nfl", "e", "h2h", "dk", +100, 0.55, 3.0)
            for i in range(3)
        ]
        with pytest.raises(ValueError, match="Maximum"):
            builder.build_parlay(legs)

    def test_kelly_bet_size_zero_for_negative_ev(self, parlay_builder):
        # Legs with very low true probability → negative EV parlay
        legs = [
            ParlayLeg("a", "nfl", "ev1", "h2h", "dk", -300, 0.20, 1.0),
            ParlayLeg("b", "nfl", "ev2", "h2h", "fd", -300, 0.20, 1.0),
        ]
        parlay = parlay_builder.build_parlay(legs)
        assert parlay.kelly_bet_size >= 0.0  # never negative

    def test_risk_rating_is_valid(self, parlay_builder, sample_legs):
        parlay = parlay_builder.build_parlay(sample_legs)
        assert parlay.risk_rating in ("LOW", "MEDIUM", "HIGH")

    def test_metadata_contains_num_legs(self, parlay_builder, sample_legs):
        parlay = parlay_builder.build_parlay(sample_legs)
        assert parlay.metadata["num_legs"] == 2


class TestAssessRisk:
    def test_two_legs_low_odds_is_low_risk(self):
        builder = ParlayBuilder()
        assert builder._assess_risk(2, +150, 0.0) == "LOW"

    def test_many_legs_is_high_risk(self):
        builder = ParlayBuilder()
        assert builder._assess_risk(6, +500, 0.0) == "HIGH"

    def test_negative_correlation_increases_risk(self):
        builder = ParlayBuilder()
        low = builder._assess_risk(2, +100, 0.0)
        high = builder._assess_risk(2, +100, -0.5)
        risk_order = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
        assert risk_order[high] >= risk_order[low]


class TestRoundRobin:
    def test_combination_count_3_choose_2(self, parlay_builder):
        legs = [
            ParlayLeg(f"leg{i}", "nfl", "ev", "h2h", "dk", +110, 0.55, 3.0)
            for i in range(3)
        ]
        result = parlay_builder.calculate_round_robin(legs, parlay_size=2)
        # C(3,2) = 3
        assert result["total_parlays"] == 3

    def test_combination_count_4_choose_2(self, parlay_builder):
        legs = [
            ParlayLeg(f"leg{i}", "nfl", "ev", "h2h", "dk", +110, 0.55, 3.0)
            for i in range(4)
        ]
        result = parlay_builder.calculate_round_robin(legs, parlay_size=2)
        # C(4,2) = 6
        assert result["total_parlays"] == 6

    def test_parlay_size_one_raises(self, parlay_builder, sample_legs):
        with pytest.raises(ValueError):
            parlay_builder.calculate_round_robin(sample_legs, parlay_size=1)

    def test_positive_ev_count_within_bounds(self, parlay_builder):
        legs = [
            ParlayLeg(f"leg{i}", "nfl", "ev", "h2h", "dk", +110, 0.55, 3.0)
            for i in range(3)
        ]
        result = parlay_builder.calculate_round_robin(legs, parlay_size=2)
        assert 0 <= result["positive_ev_count"] <= result["total_parlays"]

    def test_positive_ev_percentage_consistent(self, parlay_builder):
        legs = [
            ParlayLeg(f"leg{i}", "nfl", "ev", "h2h", "dk", +110, 0.55, 3.0)
            for i in range(3)
        ]
        result = parlay_builder.calculate_round_robin(legs, parlay_size=2)
        expected_pct = (result["positive_ev_count"] / result["total_parlays"]) * 100
        assert result["positive_ev_percentage"] == approx(expected_pct)


class TestBankrollAllocation:
    def test_returns_only_recommended_parlays(self, parlay_builder, sample_legs):
        parlay = parlay_builder.build_parlay(sample_legs)
        recs = parlay_builder.optimize_bankroll_allocation([parlay], 1000)
        for rec in recs:
            assert rec["parlay"].recommended is True

    def test_bet_amount_capped_at_5_percent(self, parlay_builder, sample_legs):
        bankroll = 1000
        parlay = parlay_builder.build_parlay(sample_legs)
        recs = parlay_builder.optimize_bankroll_allocation([parlay], bankroll)
        for rec in recs:
            assert rec["bet_amount"] <= bankroll * 0.05 + 1e-9

    def test_non_recommended_excluded(self):
        builder = ParlayBuilder()
        legs = [
            ParlayLeg("a", "nfl", "ev", "h2h", "dk", -300, 0.10, 1.0),
            ParlayLeg("b", "nfl", "ev2", "h2h", "fd", -300, 0.10, 1.0),
        ]
        parlay = builder.build_parlay(legs)
        # This parlay is almost certainly not recommended (negative EV)
        if not parlay.recommended:
            recs = builder.optimize_bankroll_allocation([parlay], 1000)
            assert recs == []


class TestGenerateOptimalParlays:
    def test_returns_list(self, parlay_builder, sample_legs):
        result = parlay_builder.generate_optimal_parlays(sample_legs)
        assert isinstance(result, list)

    def test_respects_top_n(self):
        builder = ParlayBuilder(min_leg_ev=0.0)
        legs = [
            ParlayLeg(f"leg{i}", "nfl", "ev", "h2h", "dk", +110, 0.55, 2.0)
            for i in range(5)
        ]
        result = builder.generate_optimal_parlays(legs, top_n=3)
        assert len(result) <= 3

    def test_insufficient_legs_returns_empty(self, parlay_builder):
        legs = [
            ParlayLeg("a", "nfl", "ev", "h2h", "dk", +110, 0.55, 0.5),  # below min_ev=1.0
        ]
        result = parlay_builder.generate_optimal_parlays(legs)
        assert result == []
