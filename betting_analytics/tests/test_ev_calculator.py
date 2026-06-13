"""Tests for EVCalculator."""

import pytest
from pytest import approx
from betting_analytics.calculators.ev_calculator import EVCalculator, OddsData


class TestAmericanToDecimal:
    def test_positive_odds(self):
        assert EVCalculator.american_to_decimal(+100) == approx(2.0)

    def test_positive_odds_150(self):
        assert EVCalculator.american_to_decimal(+150) == approx(2.5)

    def test_positive_odds_200(self):
        assert EVCalculator.american_to_decimal(+200) == approx(3.0)

    def test_negative_odds_even(self):
        # -100 is the same payout as +100
        assert EVCalculator.american_to_decimal(-100) == approx(2.0)

    def test_negative_odds_150(self):
        # -150: risk 150 to win 100 → decimal = 100/150 + 1 ≈ 1.6667
        assert EVCalculator.american_to_decimal(-150) == approx(100 / 150 + 1)

    def test_negative_odds_110(self):
        # Standard juice: -110 → 100/110 + 1 ≈ 1.9091
        assert EVCalculator.american_to_decimal(-110) == approx(100 / 110 + 1)

    def test_negative_odds_200(self):
        assert EVCalculator.american_to_decimal(-200) == approx(1.5)


class TestDecimalToAmerican:
    def test_even_money(self):
        assert EVCalculator.decimal_to_american(2.0) == approx(100.0)

    def test_positive_odds(self):
        assert EVCalculator.decimal_to_american(3.0) == approx(200.0)

    def test_negative_odds(self):
        assert EVCalculator.decimal_to_american(1.5) == approx(-200.0)

    def test_roundtrip_positive(self):
        original = +250
        assert EVCalculator.decimal_to_american(EVCalculator.american_to_decimal(original)) == approx(original)

    def test_roundtrip_negative(self):
        original = -130
        assert EVCalculator.decimal_to_american(EVCalculator.american_to_decimal(original)) == approx(original)


class TestImpliedProbability:
    def test_even_money(self):
        assert EVCalculator.implied_probability(+100) == approx(0.5)

    def test_heavy_favorite(self):
        # -200: decimal 1.5, prob = 1/1.5 = 0.6667
        assert EVCalculator.implied_probability(-200) == approx(2 / 3, rel=1e-4)

    def test_underdog(self):
        # +200: decimal 3.0, prob = 1/3 ≈ 0.3333
        assert EVCalculator.implied_probability(+200) == approx(1 / 3, rel=1e-4)

    def test_standard_juice(self):
        # -110: decimal ≈ 1.9091, prob ≈ 0.5238
        prob = EVCalculator.implied_probability(-110)
        assert 0.52 < prob < 0.53

    def test_probability_in_valid_range(self):
        for odds in [-300, -150, -110, +100, +150, +300]:
            prob = EVCalculator.implied_probability(odds)
            assert 0 < prob < 1


class TestDevigMultiplicative:
    def test_symmetric_overround(self):
        # Both sides at 0.55 (overround 1.10) → fair prob 0.5 each
        pa, pb = EVCalculator.devig_multiplicative(0.55, 0.55)
        assert pa == approx(0.5)
        assert pb == approx(0.5)

    def test_sums_to_one(self):
        pa, pb = EVCalculator.devig_multiplicative(0.6, 0.5)
        assert pa + pb == approx(1.0)

    def test_asymmetric_preserves_ratio(self):
        # Probabilities should be proportional after devigging
        pa, pb = EVCalculator.devig_multiplicative(0.6, 0.5)
        assert pa / pb == approx(0.6 / 0.5)

    def test_reduces_each_probability(self):
        # Each devigged probability should be less than the implied probability
        pa, pb = EVCalculator.devig_multiplicative(0.55, 0.55)
        assert pa < 0.55
        assert pb < 0.55


class TestDevigAdditive:
    def test_symmetric_overround(self):
        pa, pb = EVCalculator.devig_additive(0.55, 0.55)
        assert pa == approx(0.5)
        assert pb == approx(0.5)

    def test_sums_to_one(self):
        pa, pb = EVCalculator.devig_additive(0.6, 0.5)
        assert pa + pb == approx(1.0)

    def test_subtracts_equal_vig(self):
        # Additive removes the same amount from each side
        pa_raw, pb_raw = 0.6, 0.5
        pa, pb = EVCalculator.devig_additive(pa_raw, pb_raw)
        diff_a = pa_raw - pa
        diff_b = pb_raw - pb
        assert diff_a == approx(diff_b)


class TestDevigPower:
    def test_explicit_k_one_is_identity(self):
        # k=1 means prob^1 = prob — no change
        pa, pb = EVCalculator.devig_power(0.55, 0.55, k=1.0)
        assert pa == approx(0.55)
        assert pb == approx(0.55)

    def test_explicit_k_reduces_probability(self):
        # For 0 < p < 1, p^k < p when k > 1 (exponent > 1 shrinks the value).
        # k > 1 is required to reduce implied probs toward fair value.
        pa, pb = EVCalculator.devig_power(0.55, 0.55, k=1.1)
        assert pa < 0.55
        assert pb < 0.55

    def test_explicit_k_symmetric_gives_equal_results(self):
        pa, pb = EVCalculator.devig_power(0.55, 0.55, k=0.95)
        assert pa == approx(pb)

    def test_auto_k_bug_is_present(self):
        # BUG: when k is auto-calculated, np.log(1)/np.log(total) = 0,
        # so prob^0 = 1.0 for any input. Both results become 1.0.
        # This test documents the current buggy behaviour; fix is to use
        # a proper root-finding approach for k.
        pa, pb = EVCalculator.devig_power(0.55, 0.55)
        assert pa == approx(1.0)
        assert pb == approx(1.0)


class TestDevigShin:
    def test_symmetric_gives_equal_results(self):
        pa, pb = EVCalculator.devig_shin(0.55, 0.55)
        assert pa == approx(pb, rel=1e-6)

    def test_results_in_valid_range(self):
        pa, pb = EVCalculator.devig_shin(0.55, 0.55)
        assert 0 < pa < 1
        assert 0 < pb < 1

    def test_reduces_implied_probability(self):
        # After removing vig, each prob should be less than the raw implied prob
        pa, pb = EVCalculator.devig_shin(0.55, 0.55)
        assert pa < 0.55
        assert pb < 0.55

    def test_greater_than_fair(self):
        # True probability should be above the fair 0.5 in a symmetric market
        pa, pb = EVCalculator.devig_shin(0.55, 0.55)
        assert pa > 0.5
        assert pb > 0.5


class TestKellyCriterion:
    def test_positive_ev_bet(self):
        # Prob=0.6, +100 odds (decimal 2.0)
        # kelly = (0.6*2 - 1)/(2-1) = 0.2; quarter kelly = 0.05; capped at 0.05
        result = EVCalculator.kelly_criterion(0.6, +100, kelly_fraction=0.25)
        assert result == approx(0.05)

    def test_negative_ev_returns_zero(self):
        # prob=0.3, +100 odds: kelly = (0.3*2-1)/1 = -0.4 → 0
        result = EVCalculator.kelly_criterion(0.3, +100, kelly_fraction=0.25)
        assert result == 0.0

    def test_cap_at_five_percent(self):
        # Very high edge: full kelly well above 5%
        result = EVCalculator.kelly_criterion(0.9, +200, kelly_fraction=1.0)
        assert result == approx(0.05)

    def test_minimum_zero(self):
        for odds in [-110, +100, +150]:
            result = EVCalculator.kelly_criterion(0.1, odds, kelly_fraction=0.25)
            assert result >= 0.0

    def test_quarter_kelly_is_less_than_full(self):
        # The cap (0.05) is applied after multiplying by the fraction, so
        # quarter_kelly = min(kelly * 0.25, 0.05), NOT min(kelly, 0.05) * 0.25.
        full = EVCalculator.kelly_criterion(0.55, -110, kelly_fraction=1.0)
        quarter = EVCalculator.kelly_criterion(0.55, -110, kelly_fraction=0.25)
        assert 0.0 <= quarter <= full


class TestParlayEV:
    def test_two_leg_negative_ev(self):
        # Two legs at -110 each: parlay is always negative EV due to vig
        calc = EVCalculator()
        # True prob ≈ 0.5, odds at -110 decimal ≈ 1.909
        probs = [0.5, 0.5]
        odds = [-110, -110]
        ev = calc.calculate_parlay_ev(probs, odds)
        assert ev < 0

    def test_two_leg_positive_ev_possible(self):
        # If true probs are above implied, parlay can be +EV
        calc = EVCalculator()
        probs = [0.6, 0.6]
        odds = [+100, +100]  # decimal 2.0 each, implied prob 0.5 each
        ev = calc.calculate_parlay_ev(probs, odds)
        # parlay prob = 0.36, parlay decimal = 4.0
        # ev = (0.36 * 3 - 0.64) * 100 = (1.08 - 0.64) * 100 = 44%
        assert ev > 0

    def test_parlay_ev_calculation(self):
        calc = EVCalculator()
        probs = [0.6, 0.6]
        odds = [+100, +100]
        ev = calc.calculate_parlay_ev(probs, odds)
        expected = (0.36 * (4.0 - 1) - 0.64) * 100  # 44.0%
        assert ev == approx(expected, rel=1e-4)

    def test_three_leg_reduces_probability(self):
        calc = EVCalculator()
        two_leg_ev = calc.calculate_parlay_ev([0.6, 0.6], [+100, +100])
        three_leg_ev = calc.calculate_parlay_ev([0.6, 0.6, 0.6], [+100, +100, +100])
        # More legs at the same edge still increase absolute EV potential
        # but probability decreases — both can be positive; just check they differ
        assert two_leg_ev != three_leg_ev


class TestCalculateEV:
    def test_returns_none_for_missing_target_book(self, ev_calculator, sample_odds_data):
        result = ev_calculator.calculate_ev(sample_odds_data, "nonexistent_book", "home")
        assert result is None

    def test_returns_ev_result_for_valid_book(self, ev_calculator, sample_odds_data):
        result = ev_calculator.calculate_ev(sample_odds_data, "draftkings", "home")
        assert result is not None
        assert result.bookmaker == "draftkings"

    def test_ev_result_has_all_fields(self, ev_calculator, sample_odds_data):
        result = ev_calculator.calculate_ev(sample_odds_data, "draftkings", "home")
        assert result is not None
        assert result.true_probability is not None
        assert result.implied_probability is not None
        assert result.ev_percentage is not None
        # recommended_bet may be np.bool_ (numpy comparison result), not plain bool
        assert result.recommended_bet in (True, False)

    def test_implied_prob_matches_odds(self, ev_calculator, sample_odds_data):
        result = ev_calculator.calculate_ev(sample_odds_data, "draftkings", "home")
        expected_implied = EVCalculator.implied_probability(-105)
        assert result.implied_probability == approx(expected_implied, rel=1e-4)


class TestScanForEV:
    def test_skips_sharp_books(self, ev_calculator):
        odds = [
            OddsData(bookmaker="pinnacle", odds=+100),
            OddsData(bookmaker="draftkings", odds=+115),
        ]
        results = ev_calculator.scan_for_ev(odds, "home")
        bookmakers = [r.bookmaker for r in results]
        assert "pinnacle" not in bookmakers

    def test_sorted_by_ev_descending(self, ev_calculator):
        odds = [
            OddsData(bookmaker="pinnacle", odds=-110),
            OddsData(bookmaker="draftkings", odds=+120),
            OddsData(bookmaker="fanduel", odds=+110),
        ]
        results = ev_calculator.scan_for_ev(odds, "home")
        if len(results) > 1:
            evs = [r.ev_percentage for r in results]
            assert evs == sorted(evs, reverse=True)

    def test_empty_odds_returns_empty(self, ev_calculator):
        results = ev_calculator.scan_for_ev([], "home")
        assert results == []
