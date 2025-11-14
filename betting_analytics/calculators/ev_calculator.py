"""
Expected Value (EV) Calculator
Calculates +EV bets by devigging odds and comparing to market prices.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class OddsData:
    """Container for odds data."""
    bookmaker: str
    odds: float  # American odds
    line: Optional[float] = None  # For spreads/totals
    market_type: str = 'h2h'  # h2h, spread, total, etc.


@dataclass
class EVResult:
    """Container for EV calculation results."""
    bookmaker: str
    odds: float
    true_probability: float
    implied_probability: float
    edge: float
    ev_percentage: float
    recommended_bet: bool
    kelly_fraction: Optional[float] = None


class EVCalculator:
    """Calculate Expected Value for betting opportunities."""

    def __init__(self, sharp_books: List[str] = None, min_edge: float = 2.0):
        """Initialize EV calculator.

        Args:
            sharp_books: List of sharp bookmaker names to use for true odds
            min_edge: Minimum edge percentage to consider +EV
        """
        self.sharp_books = sharp_books or ['pinnacle', 'bookmaker', 'circa']
        self.min_edge = min_edge

    @staticmethod
    def american_to_decimal(american_odds: float) -> float:
        """Convert American odds to decimal odds.

        Args:
            american_odds: American odds (e.g., -110, +150)

        Returns:
            Decimal odds
        """
        if american_odds > 0:
            return (american_odds / 100) + 1
        else:
            return (100 / abs(american_odds)) + 1

    @staticmethod
    def decimal_to_american(decimal_odds: float) -> float:
        """Convert decimal odds to American odds.

        Args:
            decimal_odds: Decimal odds (e.g., 2.0)

        Returns:
            American odds
        """
        if decimal_odds >= 2.0:
            return (decimal_odds - 1) * 100
        else:
            return -100 / (decimal_odds - 1)

    @staticmethod
    def implied_probability(american_odds: float) -> float:
        """Calculate implied probability from American odds.

        Args:
            american_odds: American odds

        Returns:
            Implied probability (0-1)
        """
        decimal = EVCalculator.american_to_decimal(american_odds)
        return 1 / decimal

    @staticmethod
    def devig_multiplicative(prob_a: float, prob_b: float) -> Tuple[float, float]:
        """Remove vig using multiplicative method.

        Args:
            prob_a: Implied probability of outcome A
            prob_b: Implied probability of outcome B

        Returns:
            Tuple of true probabilities (prob_a, prob_b)
        """
        total = prob_a + prob_b
        return prob_a / total, prob_b / total

    @staticmethod
    def devig_additive(prob_a: float, prob_b: float) -> Tuple[float, float]:
        """Remove vig using additive method.

        Args:
            prob_a: Implied probability of outcome A
            prob_b: Implied probability of outcome B

        Returns:
            Tuple of true probabilities (prob_a, prob_b)
        """
        overround = prob_a + prob_b - 1
        return prob_a - (overround / 2), prob_b - (overround / 2)

    @staticmethod
    def devig_power(prob_a: float, prob_b: float, k: float = None) -> Tuple[float, float]:
        """Remove vig using power method.

        Args:
            prob_a: Implied probability of outcome A
            prob_b: Implied probability of outcome B
            k: Power parameter (auto-calculated if None)

        Returns:
            Tuple of true probabilities (prob_a, prob_b)
        """
        if k is None:
            # Calculate k to make probabilities sum to 1
            total = prob_a + prob_b
            k = np.log(1) / np.log(total)

        prob_a_true = prob_a ** k
        prob_b_true = prob_b ** k

        return prob_a_true, prob_b_true

    @staticmethod
    def devig_shin(prob_a: float, prob_b: float) -> Tuple[float, float]:
        """Remove vig using Shin method (accounts for insider trading).

        Args:
            prob_a: Implied probability of outcome A
            prob_b: Implied probability of outcome B

        Returns:
            Tuple of true probabilities (prob_a, prob_b)
        """
        z = (prob_a + prob_b - 1) / (2 - (prob_a + prob_b))

        prob_a_true = (np.sqrt(z**2 + 4*(1-z)*prob_a**2) - z) / (2*(1-z))
        prob_b_true = (np.sqrt(z**2 + 4*(1-z)*prob_b**2) - z) / (2*(1-z))

        return prob_a_true, prob_b_true

    def get_true_probability(
        self,
        all_odds: List[OddsData],
        side: str,
        method: str = 'multiplicative'
    ) -> float:
        """Calculate true probability using sharp book odds.

        Args:
            all_odds: List of OddsData from different bookmakers
            side: Side to calculate ('home', 'away', 'over', 'under')
            method: Devigging method

        Returns:
            True probability estimate
        """
        # Find sharp book odds
        sharp_odds = [o for o in all_odds if o.bookmaker.lower() in self.sharp_books]

        if not sharp_odds:
            logger.warning("No sharp book odds found, using market average")
            sharp_odds = all_odds

        if len(sharp_odds) == 0:
            return None

        # Get average sharp book odds
        avg_odds = np.mean([o.odds for o in sharp_odds])
        implied_prob = self.implied_probability(avg_odds)

        # For two-way markets, we need both sides to devig
        # For now, return the devigged probability using multiplicative method
        # This assumes a standard vig of ~5%
        vig_factor = 1.05  # Typical overround
        true_prob = implied_prob / vig_factor

        return true_prob

    def calculate_ev(
        self,
        all_odds: List[OddsData],
        target_book: str,
        side: str,
        method: str = 'multiplicative'
    ) -> Optional[EVResult]:
        """Calculate EV for a specific bet.

        Args:
            all_odds: List of odds from all bookmakers
            target_book: Bookmaker to evaluate
            side: Side to bet on
            method: Devigging method

        Returns:
            EVResult or None
        """
        # Get target book odds
        target_odds_data = next((o for o in all_odds if o.bookmaker == target_book), None)

        if not target_odds_data:
            logger.warning(f"No odds found for {target_book}")
            return None

        target_odds = target_odds_data.odds

        # Calculate true probability from sharp books
        true_prob = self.get_true_probability(all_odds, side, method)

        if true_prob is None:
            return None

        # Calculate implied probability of target odds
        implied_prob = self.implied_probability(target_odds)

        # Calculate edge
        edge = true_prob - implied_prob

        # Calculate EV percentage
        decimal_odds = self.american_to_decimal(target_odds)
        ev_percentage = (true_prob * (decimal_odds - 1) - (1 - true_prob)) * 100

        # Determine if recommended
        recommended = ev_percentage >= self.min_edge

        # Calculate Kelly fraction if +EV
        kelly = None
        if recommended and decimal_odds > 0:
            kelly = (true_prob * decimal_odds - 1) / (decimal_odds - 1)

        return EVResult(
            bookmaker=target_book,
            odds=target_odds,
            true_probability=true_prob,
            implied_probability=implied_prob,
            edge=edge * 100,  # Convert to percentage
            ev_percentage=ev_percentage,
            recommended_bet=recommended,
            kelly_fraction=kelly
        )

    def scan_for_ev(
        self,
        all_odds: List[OddsData],
        side: str,
        method: str = 'multiplicative'
    ) -> List[EVResult]:
        """Scan all bookmakers for +EV opportunities.

        Args:
            all_odds: List of odds from all bookmakers
            side: Side to evaluate
            method: Devigging method

        Returns:
            List of EVResults for all books
        """
        results = []

        # Calculate true probability once
        true_prob = self.get_true_probability(all_odds, side, method)

        if true_prob is None:
            return results

        # Evaluate each bookmaker
        for odds_data in all_odds:
            # Skip sharp books (we don't bet into them typically)
            if odds_data.bookmaker.lower() in self.sharp_books:
                continue

            ev_result = self.calculate_ev(all_odds, odds_data.bookmaker, side, method)

            if ev_result and ev_result.recommended_bet:
                results.append(ev_result)

        # Sort by EV percentage
        results.sort(key=lambda x: x.ev_percentage, reverse=True)

        return results

    def calculate_parlay_ev(
        self,
        leg_probabilities: List[float],
        leg_odds: List[float]
    ) -> float:
        """Calculate EV for a parlay.

        Args:
            leg_probabilities: True probability of each leg
            leg_odds: American odds for each leg

        Returns:
            Parlay EV percentage
        """
        # Calculate parlay win probability
        parlay_prob = np.prod(leg_probabilities)

        # Calculate parlay payout
        parlay_decimal_odds = 1.0
        for odds in leg_odds:
            parlay_decimal_odds *= self.american_to_decimal(odds)

        # Calculate EV
        ev_percentage = (parlay_prob * (parlay_decimal_odds - 1) - (1 - parlay_prob)) * 100

        return ev_percentage

    @staticmethod
    def kelly_criterion(
        probability: float,
        odds: float,
        kelly_fraction: float = 0.25
    ) -> float:
        """Calculate Kelly Criterion bet size.

        Args:
            probability: True probability of winning
            odds: American odds
            kelly_fraction: Fraction of Kelly to use (0.25 = quarter Kelly)

        Returns:
            Percentage of bankroll to bet
        """
        decimal_odds = EVCalculator.american_to_decimal(odds)
        kelly = (probability * decimal_odds - 1) / (decimal_odds - 1)

        # Apply fractional Kelly
        kelly_bet = kelly * kelly_fraction

        # Never bet more than 5% of bankroll (safety check)
        return min(max(kelly_bet, 0), 0.05)
