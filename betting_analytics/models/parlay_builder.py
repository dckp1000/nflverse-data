"""
Parlay Builder
Advanced parlay builder with +EV detection and correlation analysis.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
import logging
from itertools import combinations

logger = logging.getLogger(__name__)


@dataclass
class ParlayLeg:
    """Container for a single parlay leg."""
    bet_id: str
    sport: str
    event: str
    outcome: str
    bookmaker: str
    odds: float  # American odds
    true_probability: float
    ev_percentage: float
    line: Optional[float] = None
    market_type: str = 'h2h'


@dataclass
class Parlay:
    """Container for a complete parlay."""
    legs: List[ParlayLeg]
    total_odds: float
    independent_probability: float
    adjusted_probability: float
    correlation_factor: float
    total_ev_percentage: float
    recommended: bool
    kelly_bet_size: float
    risk_rating: str
    metadata: Dict = field(default_factory=dict)


class ParlayBuilder:
    """Build and optimize parlays with +EV and correlation analysis."""

    def __init__(
        self,
        min_leg_ev: float = 1.0,
        max_legs: int = 12,
        min_legs: int = 2,
        recommended_max_legs: int = 4,
        max_parlay_odds: float = 1000,
        exclude_heavy_juice: bool = True,
        max_juice_threshold: float = -120
    ):
        """Initialize parlay builder.

        Args:
            min_leg_ev: Minimum EV percentage per leg
            max_legs: Maximum number of legs allowed
            min_legs: Minimum number of legs
            recommended_max_legs: Recommended maximum for optimal EV
            max_parlay_odds: Maximum parlay odds
            exclude_heavy_juice: Exclude legs with heavy juice
            max_juice_threshold: Maximum juice to accept (e.g., -120)
        """
        self.min_leg_ev = min_leg_ev
        self.max_legs = max_legs
        self.min_legs = min_legs
        self.recommended_max_legs = recommended_max_legs
        self.max_parlay_odds = max_parlay_odds
        self.exclude_heavy_juice = exclude_heavy_juice
        self.max_juice_threshold = max_juice_threshold

    @staticmethod
    def american_to_decimal(american_odds: float) -> float:
        """Convert American odds to decimal odds."""
        if american_odds > 0:
            return (american_odds / 100) + 1
        else:
            return (100 / abs(american_odds)) + 1

    @staticmethod
    def calculate_parlay_odds(leg_odds: List[float]) -> float:
        """Calculate total parlay odds.

        Args:
            leg_odds: List of American odds for each leg

        Returns:
            Total parlay American odds
        """
        total_decimal = 1.0
        for odds in leg_odds:
            total_decimal *= ParlayBuilder.american_to_decimal(odds)

        # Convert back to American
        if total_decimal >= 2.0:
            return (total_decimal - 1) * 100
        else:
            return -100 / (total_decimal - 1)

    def filter_legs(self, available_legs: List[ParlayLeg]) -> List[ParlayLeg]:
        """Filter legs based on criteria.

        Args:
            available_legs: List of available parlay legs

        Returns:
            Filtered list of legs
        """
        filtered = []

        for leg in available_legs:
            # Check minimum EV
            if leg.ev_percentage < self.min_leg_ev:
                continue

            # Check juice threshold
            if self.exclude_heavy_juice and leg.odds < self.max_juice_threshold:
                continue

            filtered.append(leg)

        return filtered

    def build_parlay(
        self,
        legs: List[ParlayLeg],
        correlation_analyzer=None
    ) -> Parlay:
        """Build a parlay from selected legs.

        Args:
            legs: List of parlay legs
            correlation_analyzer: Optional CorrelationAnalyzer instance

        Returns:
            Complete Parlay object
        """
        if len(legs) < self.min_legs:
            raise ValueError(f"Need at least {self.min_legs} legs for a parlay")

        if len(legs) > self.max_legs:
            raise ValueError(f"Maximum {self.max_legs} legs allowed")

        # Calculate total odds
        leg_odds = [leg.odds for leg in legs]
        total_odds = self.calculate_parlay_odds(leg_odds)

        # Calculate independent probability
        independent_prob = 1.0
        for leg in legs:
            independent_prob *= leg.true_probability

        # Calculate correlation adjustment
        correlation_factor = 1.0
        adjusted_probability = independent_prob

        if correlation_analyzer:
            # Build correlation data
            correlation_legs = [
                {
                    'outcome': leg.outcome,
                    'probability': leg.true_probability
                }
                for leg in legs
            ]

            # Get SGP analysis
            sgp_analysis = correlation_analyzer.calculate_sgp_true_odds(
                correlation_legs,
                sport=legs[0].sport
            )

            if 'adjusted_probability' in sgp_analysis:
                adjusted_probability = sgp_analysis['adjusted_probability']
                correlation_factor = sgp_analysis.get('average_correlation', 0)

        # Calculate total EV
        total_decimal = self.american_to_decimal(total_odds)
        total_ev = (adjusted_probability * (total_decimal - 1) - (1 - adjusted_probability)) * 100

        # Determine if recommended
        recommended = (
            total_ev > 0 and
            len(legs) <= self.recommended_max_legs and
            abs(total_odds) <= self.max_parlay_odds
        )

        # Calculate Kelly bet size
        if total_ev > 0:
            kelly = (adjusted_probability * total_decimal - 1) / (total_decimal - 1)
            kelly_bet_size = max(0, min(kelly * 0.25, 0.05))  # Quarter Kelly, max 5%
        else:
            kelly_bet_size = 0

        # Assess risk
        risk_rating = self._assess_risk(len(legs), total_odds, correlation_factor)

        return Parlay(
            legs=legs,
            total_odds=total_odds,
            independent_probability=independent_prob,
            adjusted_probability=adjusted_probability,
            correlation_factor=correlation_factor,
            total_ev_percentage=total_ev,
            recommended=recommended,
            kelly_bet_size=kelly_bet_size,
            risk_rating=risk_rating,
            metadata={
                'num_legs': len(legs),
                'avg_leg_ev': np.mean([leg.ev_percentage for leg in legs]),
                'total_decimal_odds': total_decimal
            }
        )

    def _assess_risk(self, num_legs: int, total_odds: float, correlation: float) -> str:
        """Assess risk level of parlay.

        Args:
            num_legs: Number of legs
            total_odds: Total parlay odds
            correlation: Correlation factor

        Returns:
            Risk rating string
        """
        risk_score = 0

        # Leg count risk
        if num_legs >= 6:
            risk_score += 3
        elif num_legs >= 4:
            risk_score += 2
        elif num_legs >= 3:
            risk_score += 1

        # Odds risk
        if abs(total_odds) >= 500:
            risk_score += 3
        elif abs(total_odds) >= 300:
            risk_score += 2
        elif abs(total_odds) >= 200:
            risk_score += 1

        # Correlation risk (negative correlation is risky)
        if correlation < -0.2:
            risk_score += 2
        elif correlation < 0:
            risk_score += 1

        # Determine rating
        if risk_score >= 6:
            return 'HIGH'
        elif risk_score >= 3:
            return 'MEDIUM'
        else:
            return 'LOW'

    def generate_optimal_parlays(
        self,
        available_legs: List[ParlayLeg],
        correlation_analyzer=None,
        target_legs: Optional[int] = None,
        top_n: int = 10
    ) -> List[Parlay]:
        """Generate optimal parlays from available legs.

        Args:
            available_legs: List of available +EV legs
            correlation_analyzer: Optional CorrelationAnalyzer
            target_legs: Specific number of legs (None for all combinations)
            top_n: Number of top parlays to return

        Returns:
            List of top parlays sorted by EV
        """
        # Filter legs
        filtered_legs = self.filter_legs(available_legs)

        if len(filtered_legs) < self.min_legs:
            logger.warning(f"Not enough legs after filtering: {len(filtered_legs)}")
            return []

        parlays = []

        # Determine leg counts to try
        if target_legs:
            leg_counts = [target_legs]
        else:
            leg_counts = range(self.min_legs, min(len(filtered_legs) + 1, self.recommended_max_legs + 1))

        # Generate combinations
        for n in leg_counts:
            for leg_combo in combinations(filtered_legs, n):
                try:
                    parlay = self.build_parlay(list(leg_combo), correlation_analyzer)
                    if parlay.recommended:
                        parlays.append(parlay)
                except Exception as e:
                    logger.error(f"Error building parlay: {e}")
                    continue

        # Sort by EV percentage
        parlays.sort(key=lambda p: p.total_ev_percentage, reverse=True)

        return parlays[:top_n]

    def build_same_game_parlay(
        self,
        event_legs: List[ParlayLeg],
        correlation_analyzer,
        optimize_for: str = 'ev'
    ) -> List[Parlay]:
        """Build optimized same-game parlays.

        Args:
            event_legs: Legs from the same game
            correlation_analyzer: CorrelationAnalyzer instance
            optimize_for: 'ev' or 'correlation'

        Returns:
            List of optimized SGPs
        """
        if not correlation_analyzer:
            raise ValueError("CorrelationAnalyzer required for SGP building")

        # Filter legs
        filtered_legs = self.filter_legs(event_legs)

        parlays = []

        # Try different combinations
        for n in range(self.min_legs, min(len(filtered_legs) + 1, 6)):  # Max 5 legs for SGP
            for leg_combo in combinations(filtered_legs, n):
                parlay = self.build_parlay(list(leg_combo), correlation_analyzer)

                if optimize_for == 'ev' and parlay.total_ev_percentage > 0:
                    parlays.append(parlay)
                elif optimize_for == 'correlation' and parlay.correlation_factor > 0.3:
                    parlays.append(parlay)

        # Sort based on optimization criteria
        if optimize_for == 'ev':
            parlays.sort(key=lambda p: p.total_ev_percentage, reverse=True)
        else:
            parlays.sort(key=lambda p: p.correlation_factor, reverse=True)

        return parlays[:10]

    def calculate_round_robin(
        self,
        legs: List[ParlayLeg],
        parlay_size: int,
        correlation_analyzer=None
    ) -> Dict:
        """Calculate round robin parlay statistics.

        Args:
            legs: List of legs to include
            parlay_size: Size of each parlay (e.g., 2 for 2-leg parlays)
            correlation_analyzer: Optional correlation analyzer

        Returns:
            Round robin analysis
        """
        if parlay_size < 2:
            raise ValueError("Parlay size must be at least 2")

        if len(legs) < parlay_size:
            raise ValueError(f"Need at least {parlay_size} legs")

        # Generate all combinations
        parlays = []
        for leg_combo in combinations(legs, parlay_size):
            parlay = self.build_parlay(list(leg_combo), correlation_analyzer)
            parlays.append(parlay)

        # Calculate statistics
        total_parlays = len(parlays)
        avg_ev = np.mean([p.total_ev_percentage for p in parlays])
        avg_odds = np.mean([p.total_odds for p in parlays])
        positive_ev_count = sum(1 for p in parlays if p.total_ev_percentage > 0)

        return {
            'total_parlays': total_parlays,
            'parlay_size': parlay_size,
            'average_ev': avg_ev,
            'average_odds': avg_odds,
            'positive_ev_count': positive_ev_count,
            'positive_ev_percentage': (positive_ev_count / total_parlays) * 100,
            'parlays': sorted(parlays, key=lambda p: p.total_ev_percentage, reverse=True)[:10]
        }

    def optimize_bankroll_allocation(
        self,
        parlays: List[Parlay],
        total_bankroll: float
    ) -> List[Dict]:
        """Optimize bankroll allocation across multiple parlays.

        Args:
            parlays: List of parlays to bet
            total_bankroll: Total bankroll available

        Returns:
            List of recommended bets with amounts
        """
        recommendations = []

        # Calculate total Kelly units
        total_kelly = sum(p.kelly_bet_size for p in parlays if p.recommended)

        for parlay in parlays:
            if not parlay.recommended:
                continue

            # Allocate based on Kelly fraction
            if total_kelly > 0:
                allocation = (parlay.kelly_bet_size / total_kelly) * total_bankroll * 0.5  # Use 50% of bankroll
            else:
                allocation = 0

            recommendations.append({
                'parlay': parlay,
                'bet_amount': min(allocation, total_bankroll * 0.05),  # Cap at 5% per bet
                'expected_value': allocation * (parlay.total_ev_percentage / 100),
                'potential_payout': allocation * self.american_to_decimal(parlay.total_odds)
            })

        return recommendations
