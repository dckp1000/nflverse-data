"""
Correlation Analyzer
Analyzes correlations between betting outcomes for SGP optimization.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from scipy import stats
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class CorrelationResult:
    """Container for correlation analysis results."""
    outcome_a: str
    outcome_b: str
    correlation: float
    correlation_strength: str  # 'strong', 'moderate', 'weak', 'none'
    sample_size: int
    p_value: float
    is_significant: bool


class CorrelationAnalyzer:
    """Analyze correlations between betting outcomes."""

    def __init__(
        self,
        strong_threshold: float = 0.7,
        moderate_threshold: float = 0.4,
        weak_threshold: float = 0.2,
        min_sample_size: int = 100
    ):
        """Initialize correlation analyzer.

        Args:
            strong_threshold: Threshold for strong correlation
            moderate_threshold: Threshold for moderate correlation
            weak_threshold: Threshold for weak correlation
            min_sample_size: Minimum sample size for reliable correlation
        """
        self.strong_threshold = strong_threshold
        self.moderate_threshold = moderate_threshold
        self.weak_threshold = weak_threshold
        self.min_sample_size = min_sample_size

        # Common NFL correlations (based on historical data)
        self.nfl_correlations = self._initialize_nfl_correlations()

        # Common NBA correlations
        self.nba_correlations = self._initialize_nba_correlations()

    def _initialize_nfl_correlations(self) -> Dict[Tuple[str, str], float]:
        """Initialize known NFL correlations from historical data.

        Returns:
            Dictionary of correlation pairs and their typical correlation
        """
        return {
            # Team performance correlations
            ('team_win', 'team_total_over'): 0.65,
            ('team_win', 'team_cover_spread'): 0.85,
            ('team_total_over', 'game_total_over'): 0.75,

            # QB correlations
            ('qb_passing_yards_over', 'team_total_over'): 0.70,
            ('qb_passing_tds_over', 'team_win'): 0.68,
            ('qb_passing_yards_over', 'wr_receiving_yards_over'): 0.72,

            # RB correlations
            ('rb_rushing_yards_over', 'team_win'): 0.45,
            ('rb_rushing_tds_over', 'team_total_over'): 0.50,

            # WR correlations
            ('wr1_receiving_yards_over', 'qb_passing_yards_over'): 0.72,
            ('wr_receiving_tds_over', 'qb_passing_tds_over'): 0.68,

            # Game script correlations
            ('favorite_win', 'game_total_under'): 0.35,
            ('underdog_cover', 'game_total_under'): 0.42,

            # Negative correlations
            ('team_a_win', 'team_b_win'): -1.0,  # Perfect negative
            ('team_a_total_over', 'opposing_def_yards_under'): -0.60,
        }

    def _initialize_nba_correlations(self) -> Dict[Tuple[str, str], float]:
        """Initialize known NBA correlations.

        Returns:
            Dictionary of correlation pairs and their typical correlation
        """
        return {
            # Player performance correlations
            ('player_points_over', 'team_total_over'): 0.68,
            ('player_assists_over', 'team_win'): 0.55,
            ('player_rebounds_over', 'game_total_under'): 0.38,

            # Team correlations
            ('team_win', 'team_cover_spread'): 0.88,
            ('team_total_over', 'game_total_over'): 0.82,

            # Pace correlations
            ('game_total_over', 'combined_threes_over'): 0.71,
            ('fast_pace', 'game_total_over'): 0.65,

            # Negative correlations
            ('team_a_win', 'team_b_win'): -1.0,
        }

    def calculate_correlation(
        self,
        outcome_a_results: List[bool],
        outcome_b_results: List[bool]
    ) -> CorrelationResult:
        """Calculate correlation between two outcomes.

        Args:
            outcome_a_results: Binary results for outcome A
            outcome_b_results: Binary results for outcome B

        Returns:
            CorrelationResult
        """
        if len(outcome_a_results) != len(outcome_b_results):
            raise ValueError("Outcome arrays must have same length")

        sample_size = len(outcome_a_results)

        # Convert to numpy arrays
        a = np.array(outcome_a_results, dtype=float)
        b = np.array(outcome_b_results, dtype=float)

        # Calculate Pearson correlation
        correlation, p_value = stats.pearsonr(a, b)

        # Determine correlation strength
        abs_corr = abs(correlation)
        if abs_corr >= self.strong_threshold:
            strength = 'strong'
        elif abs_corr >= self.moderate_threshold:
            strength = 'moderate'
        elif abs_corr >= self.weak_threshold:
            strength = 'weak'
        else:
            strength = 'none'

        # Check if significant (p < 0.05)
        is_significant = p_value < 0.05 and sample_size >= self.min_sample_size

        return CorrelationResult(
            outcome_a='outcome_a',
            outcome_b='outcome_b',
            correlation=correlation,
            correlation_strength=strength,
            sample_size=sample_size,
            p_value=p_value,
            is_significant=is_significant
        )

    def get_known_correlation(
        self,
        outcome_a: str,
        outcome_b: str,
        sport: str = 'nfl'
    ) -> Optional[float]:
        """Get known correlation for outcome pair.

        Args:
            outcome_a: First outcome
            outcome_b: Second outcome
            sport: Sport type ('nfl', 'nba', etc.)

        Returns:
            Known correlation or None
        """
        correlations = self.nfl_correlations if sport.lower() == 'nfl' else self.nba_correlations

        # Try both orderings
        pair1 = (outcome_a.lower(), outcome_b.lower())
        pair2 = (outcome_b.lower(), outcome_a.lower())

        return correlations.get(pair1) or correlations.get(pair2)

    def adjust_parlay_probability(
        self,
        independent_probability: float,
        correlation: float
    ) -> float:
        """Adjust parlay probability based on correlation.

        Args:
            independent_probability: Probability assuming independence
            correlation: Correlation coefficient (-1 to 1)

        Returns:
            Adjusted probability
        """
        # Positive correlation increases probability
        # Negative correlation decreases probability

        # Simple adjustment model
        adjustment_factor = 1 + (correlation * 0.2)  # Max 20% adjustment
        adjusted_prob = independent_probability * adjustment_factor

        # Ensure probability stays in valid range
        return max(0.0, min(1.0, adjusted_prob))

    def calculate_sgp_true_odds(
        self,
        legs: List[Dict],
        sport: str = 'nfl'
    ) -> Dict:
        """Calculate true odds for same-game parlay accounting for correlation.

        Args:
            legs: List of parlay legs with probabilities
            sport: Sport type

        Returns:
            SGP analysis with adjusted probability
        """
        if len(legs) < 2:
            return {
                'error': 'Need at least 2 legs for SGP analysis'
            }

        # Calculate independent probability
        independent_prob = 1.0
        for leg in legs:
            independent_prob *= leg.get('probability', 0.5)

        # Analyze correlations between legs
        total_correlation = 0.0
        correlation_count = 0

        for i, leg_a in enumerate(legs):
            for leg_b in legs[i+1:]:
                outcome_a = leg_a.get('outcome', '')
                outcome_b = leg_b.get('outcome', '')

                correlation = self.get_known_correlation(outcome_a, outcome_b, sport)

                if correlation is not None:
                    total_correlation += correlation
                    correlation_count += 1

        # Calculate average correlation
        avg_correlation = total_correlation / correlation_count if correlation_count > 0 else 0

        # Adjust probability based on correlation
        adjusted_prob = self.adjust_parlay_probability(independent_prob, avg_correlation)

        # Calculate implied odds
        if adjusted_prob > 0:
            decimal_odds = 1 / adjusted_prob
            if decimal_odds >= 2.0:
                american_odds = (decimal_odds - 1) * 100
            else:
                american_odds = -100 / (decimal_odds - 1)
        else:
            american_odds = None

        return {
            'independent_probability': independent_prob,
            'average_correlation': avg_correlation,
            'adjusted_probability': adjusted_prob,
            'true_american_odds': american_odds,
            'correlation_count': correlation_count,
            'correlation_strength': self._get_strength(avg_correlation)
        }

    def _get_strength(self, correlation: float) -> str:
        """Get correlation strength label."""
        abs_corr = abs(correlation)
        if abs_corr >= self.strong_threshold:
            return 'strong'
        elif abs_corr >= self.moderate_threshold:
            return 'moderate'
        elif abs_corr >= self.weak_threshold:
            return 'weak'
        else:
            return 'none'

    def suggest_correlated_legs(
        self,
        base_leg: str,
        sport: str = 'nfl',
        positive_only: bool = True
    ) -> List[Dict]:
        """Suggest additional legs that are correlated with base leg.

        Args:
            base_leg: Base parlay leg
            sport: Sport type
            positive_only: Only suggest positively correlated legs

        Returns:
            List of suggested correlated legs
        """
        correlations = self.nfl_correlations if sport.lower() == 'nfl' else self.nba_correlations

        suggestions = []

        for (outcome_a, outcome_b), corr in correlations.items():
            if positive_only and corr <= 0:
                continue

            if base_leg.lower() in outcome_a:
                suggestions.append({
                    'suggested_leg': outcome_b,
                    'correlation': corr,
                    'strength': self._get_strength(corr)
                })
            elif base_leg.lower() in outcome_b:
                suggestions.append({
                    'suggested_leg': outcome_a,
                    'correlation': corr,
                    'strength': self._get_strength(corr)
                })

        # Sort by correlation strength
        suggestions.sort(key=lambda x: abs(x['correlation']), reverse=True)

        return suggestions

    def estimate_sportsbook_sgp_markup(
        self,
        num_legs: int,
        avg_correlation: float
    ) -> float:
        """Estimate typical sportsbook markup on SGP.

        Args:
            num_legs: Number of parlay legs
            avg_correlation: Average correlation between legs

        Returns:
            Estimated markup percentage
        """
        # Base markup
        base_markup = 0.05  # 5% base

        # Correlation markup
        correlation_markup = abs(avg_correlation) * 0.15  # Up to 15% for strong correlation

        # Multi-leg markup
        leg_markup = (num_legs - 2) * 0.02  # 2% per additional leg beyond 2

        total_markup = base_markup + correlation_markup + leg_markup

        return min(total_markup, 0.30)  # Cap at 30% markup

    def monte_carlo_sgp_simulation(
        self,
        legs: List[Dict],
        correlation_matrix: np.ndarray = None,
        simulations: int = 10000
    ) -> Dict:
        """Run Monte Carlo simulation for SGP with correlations.

        Args:
            legs: List of parlay legs with probabilities
            correlation_matrix: Correlation matrix between legs
            simulations: Number of simulations to run

        Returns:
            Simulation results
        """
        n_legs = len(legs)

        # Extract probabilities
        probabilities = [leg.get('probability', 0.5) for leg in legs]

        # If no correlation matrix provided, assume independence
        if correlation_matrix is None:
            correlation_matrix = np.eye(n_legs)

        # Generate correlated random variables
        # Convert probabilities to normal distribution parameters
        # Using inverse CDF transformation

        wins = 0
        outcomes = []

        for _ in range(simulations):
            # Generate correlated uniform random variables
            # Using Gaussian copula approach
            normal_samples = np.random.multivariate_normal(
                mean=np.zeros(n_legs),
                cov=correlation_matrix
            )

            # Transform to uniform [0,1]
            uniform_samples = stats.norm.cdf(normal_samples)

            # Check if each leg wins
            leg_wins = uniform_samples < probabilities

            # Check if parlay wins (all legs win)
            if all(leg_wins):
                wins += 1
                outcomes.append(True)
            else:
                outcomes.append(False)

        win_probability = wins / simulations

        return {
            'simulations': simulations,
            'wins': wins,
            'win_probability': win_probability,
            'confidence_interval_95': (
                win_probability - 1.96 * np.sqrt(win_probability * (1 - win_probability) / simulations),
                win_probability + 1.96 * np.sqrt(win_probability * (1 - win_probability) / simulations)
            )
        }
