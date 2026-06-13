"""Tests for HedgeCalculator."""

import pytest
from pytest import approx
from betting_analytics.calculators.hedge_calculator import HedgeCalculator


class TestAmericanToDecimal:
    """HedgeCalculator has its own copy of this static method."""

    def test_positive(self):
        assert HedgeCalculator.american_to_decimal(+200) == approx(3.0)

    def test_negative(self):
        assert HedgeCalculator.american_to_decimal(-200) == approx(1.5)

    def test_even(self):
        assert HedgeCalculator.american_to_decimal(+100) == approx(2.0)


class TestArbitrageCalculator:
    def test_no_arbitrage_with_standard_juice(self, hedge_calculator):
        # -110/-110 market: implied sum > 1, no arb
        result = hedge_calculator.arbitrage_calculator(-110, -110)
        assert result["arbitrage_exists"] is False
        assert result["implied_probability_sum"] > 1.0

    def test_arbitrage_exists_with_favorable_odds(self, hedge_calculator):
        # +200/+200: implied sum = 1/3 + 1/3 = 0.667 < 1 → huge arb
        result = hedge_calculator.arbitrage_calculator(+200, +200)
        assert result["arbitrage_exists"] is True
        assert result["implied_probability_sum"] == approx(2 / 3, rel=1e-4)

    def test_arbitrage_stakes_sum_to_total(self, hedge_calculator):
        total_stake = 100
        result = hedge_calculator.arbitrage_calculator(+200, +200, total_stake)
        assert result["stake_on_a"] + result["stake_on_b"] == approx(total_stake)

    def test_arbitrage_equal_profit_both_sides(self, hedge_calculator):
        # +200/+200: symmetric → equal stakes, equal profit
        result = hedge_calculator.arbitrage_calculator(+200, +200, 100)
        dec = HedgeCalculator.american_to_decimal(+200)  # 3.0
        profit_a = result["stake_on_a"] * dec - 100
        profit_b = result["stake_on_b"] * dec - 100
        assert profit_a == approx(profit_b, rel=1e-4)

    def test_arbitrage_guaranteed_profit_positive(self, hedge_calculator):
        result = hedge_calculator.arbitrage_calculator(+200, +200, 100)
        assert result["guaranteed_profit"] > 0

    def test_boundary_exactly_100_percent(self, hedge_calculator):
        # Even money on both sides of the same book: implied sum = 1.0, no arb
        result = hedge_calculator.arbitrage_calculator(+100, -100)
        # +100 → decimal 2.0, -100 → decimal 2.0, sum = 0.5 + 0.5 = 1.0
        assert result["arbitrage_exists"] is False


class TestMiddleOpportunity:
    def test_middle_exists_when_lines_separated(self, hedge_calculator):
        # Bet A: +3.5, Bet B: -2.5 → middle window is 2.5 to 3.5
        result = hedge_calculator.middle_opportunity(-110, 3.5, -110, -2.5, stake=100)
        assert result["middle_exists"] is True

    def test_middle_window_is_correct(self, hedge_calculator):
        result = hedge_calculator.middle_opportunity(-110, 3.5, -110, -2.5, stake=100)
        assert result["middle_range"] == (-2.5, 3.5)

    def test_no_middle_when_lines_equal_or_crossed(self, hedge_calculator):
        # Same line on both sides — no middle
        result = hedge_calculator.middle_opportunity(-110, 3.0, -110, 3.0, stake=100)
        assert result["middle_exists"] is False

    def test_total_risk_is_double_stake(self, hedge_calculator):
        stake = 100
        result = hedge_calculator.middle_opportunity(-110, 3.5, -110, -2.5, stake=stake)
        assert result["total_risk"] == approx(stake * 2)

    def test_profit_if_middle_is_positive(self, hedge_calculator):
        result = hedge_calculator.middle_opportunity(-110, 3.5, -110, -2.5, stake=100)
        assert result["profit_if_middle"] > 0


class TestFullHedge:
    """
    For a full hedge:
      If original wins:  potential_payout - original_bet - hedge_amount = profit
      If hedge wins:     hedge_amount * hedge_decimal - original_bet - hedge_amount = profit

    Setting equal → hedge_amount = potential_payout / hedge_decimal.

    NOTE: the current implementation uses hedge_amount = potential_payout / (hedge_decimal + 1),
    which is incorrect. Tests below document the CORRECT expected behaviour.
    """

    def test_profits_are_equal_both_sides(self, hedge_calculator):
        """A full hedge must lock in equal profit regardless of which side wins."""
        result = hedge_calculator.calculate_full_hedge(
            original_bet=100,
            original_odds=+200,  # decimal 3.0, payout 300
            hedge_odds=-150,     # decimal 1.6667
        )
        original_dec = HedgeCalculator.american_to_decimal(+200)
        hedge_dec = HedgeCalculator.american_to_decimal(-150)
        potential_payout = 100 * original_dec  # 300

        profit_if_orig = potential_payout - 100 - result.hedge_amount
        profit_if_hedge = result.hedge_amount * hedge_dec - 100 - result.hedge_amount

        assert profit_if_orig == approx(profit_if_hedge, rel=1e-4), (
            "BUG: profits differ between outcomes. "
            "hedge_amount should be potential_payout / hedge_decimal, "
            "not potential_payout / (hedge_decimal + 1)."
        )

    def test_guaranteed_profit_equals_reported_profit(self, hedge_calculator):
        result = hedge_calculator.calculate_full_hedge(100, +200, -150)
        original_dec = HedgeCalculator.american_to_decimal(+200)
        hedge_dec = HedgeCalculator.american_to_decimal(-150)
        potential_payout = 100 * original_dec

        true_profit = potential_payout - 100 - result.hedge_amount
        assert result.guaranteed_profit == approx(true_profit, rel=1e-4)

    def test_hedge_amount_formula(self, hedge_calculator):
        """Correct hedge: hedge_amount = potential_payout / hedge_decimal."""
        original_bet = 100
        original_odds = +200
        hedge_odds = -150

        result = hedge_calculator.calculate_full_hedge(original_bet, original_odds, hedge_odds)

        original_dec = HedgeCalculator.american_to_decimal(original_odds)
        hedge_dec = HedgeCalculator.american_to_decimal(hedge_odds)
        expected_hedge = (original_bet * original_dec) / hedge_dec  # 300 / 1.6667 = 180

        assert result.hedge_amount == approx(expected_hedge, rel=1e-3), (
            f"BUG: hedge_amount={result.hedge_amount:.2f} but should be {expected_hedge:.2f}. "
            "Formula uses (hedge_decimal + 1) divisor instead of hedge_decimal."
        )

    def test_recommended_when_profit_exceeds_threshold(self):
        calc = HedgeCalculator(min_profit_percentage=5.0)
        # +300 → -120 should be a healthy hedge
        result = calc.calculate_full_hedge(100, +300, -120)
        if result.guaranteed_profit > 0:
            profit_pct = (result.guaranteed_profit / 100) * 100
            assert result.recommended == (profit_pct >= 5.0)

    def test_potential_payout_correct(self, hedge_calculator):
        result = hedge_calculator.calculate_full_hedge(100, +200, -150)
        assert result.potential_payout == approx(100 * 3.0)


class TestPartialHedges:
    def test_returns_correct_number_of_options(self, hedge_calculator):
        options = hedge_calculator.calculate_partial_hedges(100, +200, -150)
        assert len(options) == 4  # default: [25, 50, 75, 100]

    def test_100_percent_matches_full_hedge(self, hedge_calculator):
        full = hedge_calculator.calculate_full_hedge(100, +200, -150)
        options = hedge_calculator.calculate_partial_hedges(100, +200, -150)
        full_option = next(o for o in options if o["hedge_percentage"] == 100)
        assert full_option["hedge_amount"] == approx(full.hedge_amount, rel=1e-4)

    def test_hedge_amounts_scale_linearly(self, hedge_calculator):
        options = hedge_calculator.calculate_partial_hedges(100, +200, -150)
        by_pct = {o["hedge_percentage"]: o["hedge_amount"] for o in options}
        assert by_pct[50] == approx(by_pct[100] * 0.5, rel=1e-4)
        assert by_pct[25] == approx(by_pct[100] * 0.25, rel=1e-4)

    def test_percentages_match_request(self, hedge_calculator):
        custom_pcts = [10, 50, 90]
        options = hedge_calculator.calculate_partial_hedges(100, +200, -150, custom_pcts)
        returned_pcts = [o["hedge_percentage"] for o in options]
        assert returned_pcts == custom_pcts


class TestCashOutCalculator:
    def test_returns_required_keys(self, hedge_calculator):
        result = hedge_calculator.cash_out_calculator(100, +200, +150, 0.7)
        assert "original_bet" in result
        assert "potential_payout" in result
        assert "fair_cash_out_value" in result
        assert "hedge_guaranteed_profit" in result
        assert "recommend_hedge" in result

    def test_fair_value_scales_with_probability(self, hedge_calculator):
        result_high = hedge_calculator.cash_out_calculator(100, +200, +150, 0.9)
        result_low = hedge_calculator.cash_out_calculator(100, +200, +150, 0.1)
        assert result_high["fair_cash_out_value"] > result_low["fair_cash_out_value"]

    def test_potential_payout_matches_original_odds(self, hedge_calculator):
        result = hedge_calculator.cash_out_calculator(100, +200, +150)
        assert result["potential_payout"] == approx(100 * 3.0)


class TestParlayHedge:
    def test_single_remaining_leg(self, hedge_calculator):
        remaining = [{"odds": -110}]
        result = hedge_calculator.calculate_parlay_hedge(100, remaining, -120)
        assert result is not None
        assert result.original_bet_amount == approx(100)

    def test_multiple_remaining_legs(self, hedge_calculator):
        remaining = [{"odds": +150}, {"odds": -130}]
        result = hedge_calculator.calculate_parlay_hedge(50, remaining, -200)
        assert result is not None
