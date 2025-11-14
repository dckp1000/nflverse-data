"""
Hedge Calculator
Calculate optimal hedge bets for parlays and live bets.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class HedgeOpportunity:
    """Container for hedge opportunity results."""
    original_bet_amount: float
    original_odds: float
    potential_payout: float
    hedge_odds: float
    hedge_amount: float
    guaranteed_profit: float
    profit_percentage: float
    recommended: bool
    partial_hedge_options: Optional[List[Dict]] = None


class HedgeCalculator:
    """Calculate optimal hedge betting strategies."""

    def __init__(self, min_profit_percentage: float = 10.0):
        """Initialize hedge calculator.

        Args:
            min_profit_percentage: Minimum profit % to recommend hedging
        """
        self.min_profit_percentage = min_profit_percentage

    @staticmethod
    def american_to_decimal(american_odds: float) -> float:
        """Convert American odds to decimal odds."""
        if american_odds > 0:
            return (american_odds / 100) + 1
        else:
            return (100 / abs(american_odds)) + 1

    @staticmethod
    def decimal_to_american(decimal_odds: float) -> float:
        """Convert decimal odds to American odds."""
        if decimal_odds >= 2.0:
            return (decimal_odds - 1) * 100
        else:
            return -100 / (decimal_odds - 1)

    def calculate_full_hedge(
        self,
        original_bet: float,
        original_odds: float,
        hedge_odds: float
    ) -> HedgeOpportunity:
        """Calculate full hedge for guaranteed profit.

        Args:
            original_bet: Amount of original bet
            original_odds: American odds of original bet
            hedge_odds: American odds of hedge bet

        Returns:
            HedgeOpportunity with calculations
        """
        # Convert to decimal
        original_decimal = self.american_to_decimal(original_odds)
        hedge_decimal = self.american_to_decimal(hedge_odds)

        # Calculate potential payout from original bet
        potential_payout = original_bet * original_decimal

        # Calculate hedge amount for guaranteed profit
        # hedge_amount * hedge_decimal = potential_payout - hedge_amount
        # Solving for hedge_amount:
        hedge_amount = potential_payout / (hedge_decimal + 1)

        # Calculate guaranteed profit
        # If original wins: potential_payout - original_bet - hedge_amount
        # If hedge wins: hedge_amount * hedge_decimal - original_bet - hedge_amount
        profit_if_original_wins = potential_payout - original_bet - hedge_amount
        profit_if_hedge_wins = (hedge_amount * hedge_decimal) - original_bet - hedge_amount

        # These should be equal for full hedge
        guaranteed_profit = min(profit_if_original_wins, profit_if_hedge_wins)

        # Calculate profit percentage
        total_invested = original_bet + hedge_amount
        profit_percentage = (guaranteed_profit / original_bet) * 100

        # Determine if recommended
        recommended = profit_percentage >= self.min_profit_percentage

        return HedgeOpportunity(
            original_bet_amount=original_bet,
            original_odds=original_odds,
            potential_payout=potential_payout,
            hedge_odds=hedge_odds,
            hedge_amount=hedge_amount,
            guaranteed_profit=guaranteed_profit,
            profit_percentage=profit_percentage,
            recommended=recommended
        )

    def calculate_partial_hedges(
        self,
        original_bet: float,
        original_odds: float,
        hedge_odds: float,
        percentages: List[float] = [25, 50, 75, 100]
    ) -> List[Dict]:
        """Calculate partial hedge options.

        Args:
            original_bet: Amount of original bet
            original_odds: American odds of original bet
            hedge_odds: American odds of hedge bet
            percentages: List of hedge percentages to calculate

        Returns:
            List of partial hedge scenarios
        """
        full_hedge = self.calculate_full_hedge(original_bet, original_odds, hedge_odds)
        partial_options = []

        original_decimal = self.american_to_decimal(original_odds)
        hedge_decimal = self.american_to_decimal(hedge_odds)
        potential_payout = original_bet * original_decimal

        for pct in percentages:
            hedge_amount = (pct / 100) * full_hedge.hedge_amount

            # Calculate profits for each outcome
            profit_if_original_wins = potential_payout - original_bet - hedge_amount
            profit_if_hedge_wins = (hedge_amount * hedge_decimal) - original_bet - hedge_amount

            partial_options.append({
                'hedge_percentage': pct,
                'hedge_amount': hedge_amount,
                'profit_if_original_wins': profit_if_original_wins,
                'profit_if_hedge_wins': profit_if_hedge_wins,
                'guaranteed_profit': min(profit_if_original_wins, profit_if_hedge_wins) if pct == 100 else None
            })

        return partial_options

    def calculate_parlay_hedge(
        self,
        original_bet: float,
        remaining_legs: List[Dict],
        current_hedge_odds: float
    ) -> HedgeOpportunity:
        """Calculate hedge for a parlay with remaining legs.

        Args:
            original_bet: Original parlay bet amount
            remaining_legs: List of remaining leg odds
            current_hedge_odds: Current odds for hedging against parlay

        Returns:
            HedgeOpportunity
        """
        # Calculate parlay odds from remaining legs
        parlay_decimal = 1.0
        for leg in remaining_legs:
            leg_odds = leg.get('odds', 0)
            parlay_decimal *= self.american_to_decimal(leg_odds)

        parlay_american = self.decimal_to_american(parlay_decimal)

        return self.calculate_full_hedge(original_bet, parlay_american, current_hedge_odds)

    def live_hedge_calculator(
        self,
        original_bet: float,
        original_odds: float,
        live_odds: Dict[str, float],
        game_state: Optional[Dict] = None
    ) -> List[HedgeOpportunity]:
        """Calculate hedge opportunities based on live odds.

        Args:
            original_bet: Original bet amount
            original_odds: Original bet odds
            live_odds: Dictionary of current live odds by bookmaker
            game_state: Optional game state information

        Returns:
            List of hedge opportunities across bookmakers
        """
        opportunities = []

        for bookmaker, odds in live_odds.items():
            hedge = self.calculate_full_hedge(original_bet, original_odds, odds)
            hedge.bookmaker = bookmaker  # Add bookmaker info

            if hedge.recommended:
                opportunities.append(hedge)

        # Sort by guaranteed profit
        opportunities.sort(key=lambda x: x.guaranteed_profit, reverse=True)

        return opportunities

    def middle_opportunity(
        self,
        bet_a_odds: float,
        bet_a_line: float,
        bet_b_odds: float,
        bet_b_line: float,
        stake: float = 100
    ) -> Dict:
        """Calculate middle opportunity between two bets.

        Args:
            bet_a_odds: Odds for bet A
            bet_a_line: Line for bet A (e.g., +3.5)
            bet_b_odds: Odds for bet B
            bet_b_line: Line for bet B (e.g., -2.5)
            stake: Amount to bet on each side

        Returns:
            Middle opportunity details
        """
        decimal_a = self.american_to_decimal(bet_a_odds)
        decimal_b = self.american_to_decimal(bet_b_odds)

        # Check if middle exists
        if bet_a_line <= bet_b_line:
            return {
                'middle_exists': False,
                'reason': 'No middle opportunity - lines do not create a window'
            }

        # Calculate outcomes
        total_risk = stake * 2

        # Scenario 1: Both lose (result outside middle)
        both_lose = -total_risk

        # Scenario 2: Both win (result in middle)
        both_win = (stake * decimal_a) + (stake * decimal_b) - total_risk

        # Scenario 3: One wins (result on one side of middle)
        one_wins = -stake  # Lose one stake, push or small win on other

        return {
            'middle_exists': True,
            'middle_range': (bet_b_line, bet_a_line),
            'total_risk': total_risk,
            'profit_if_middle': both_win,
            'loss_if_miss': both_lose,
            'profit_percentage': (both_win / total_risk) * 100
        }

    def arbitrage_calculator(
        self,
        odds_a: float,
        odds_b: float,
        total_stake: float = 100
    ) -> Dict:
        """Calculate arbitrage opportunity between two outcomes.

        Args:
            odds_a: Odds for outcome A
            odds_b: Odds for outcome B
            total_stake: Total amount to invest

        Returns:
            Arbitrage calculation details
        """
        decimal_a = self.american_to_decimal(odds_a)
        decimal_b = self.american_to_decimal(odds_b)

        # Calculate implied probabilities
        implied_prob_sum = (1 / decimal_a) + (1 / decimal_b)

        # Check if arbitrage exists
        if implied_prob_sum >= 1:
            return {
                'arbitrage_exists': False,
                'implied_probability_sum': implied_prob_sum,
                'reason': 'No arbitrage - implied probabilities sum to >= 100%'
            }

        # Calculate optimal stake distribution
        stake_a = total_stake / (1 + (decimal_a / decimal_b))
        stake_b = total_stake - stake_a

        # Calculate guaranteed profit
        profit_a = (stake_a * decimal_a) - total_stake
        profit_b = (stake_b * decimal_b) - total_stake

        guaranteed_profit = min(profit_a, profit_b)
        profit_percentage = (guaranteed_profit / total_stake) * 100

        return {
            'arbitrage_exists': True,
            'implied_probability_sum': implied_prob_sum,
            'total_stake': total_stake,
            'stake_on_a': stake_a,
            'stake_on_b': stake_b,
            'guaranteed_profit': guaranteed_profit,
            'profit_percentage': profit_percentage,
            'return_on_investment': profit_percentage
        }

    def cash_out_calculator(
        self,
        original_bet: float,
        original_odds: float,
        current_odds: float,
        completed_probability: float = 0.5
    ) -> Dict:
        """Calculate optimal cash out value.

        Args:
            original_bet: Original bet amount
            original_odds: Original odds
            current_odds: Current odds for same bet
            completed_probability: Estimated probability bet will complete

        Returns:
            Cash out calculation
        """
        original_decimal = self.american_to_decimal(original_odds)
        current_decimal = self.american_to_decimal(current_odds)

        potential_payout = original_bet * original_decimal

        # Calculate fair cash out value
        fair_value = potential_payout * completed_probability

        # Calculate if hedging is better
        hedge = self.calculate_full_hedge(original_bet, original_odds, current_odds)

        return {
            'original_bet': original_bet,
            'potential_payout': potential_payout,
            'fair_cash_out_value': fair_value,
            'hedge_guaranteed_profit': hedge.guaranteed_profit,
            'recommend_hedge': hedge.recommended,
            'hedge_amount': hedge.hedge_amount if hedge.recommended else 0
        }
