"""
Example: Advanced Parlay Builder
Build optimized parlays with +EV detection and correlation analysis.
"""

import sys
sys.path.insert(0, '..')

from betting_analytics import (
    ParlayBuilder,
    ParlayLeg,
    CorrelationAnalyzer,
    config
)
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Build optimized parlays."""

    # Initialize parlay builder
    builder = ParlayBuilder(
        min_leg_ev=config.get('parlay_builder.min_leg_ev', 1.0),
        max_legs=config.get('parlay_builder.max_legs', 12),
        recommended_max_legs=config.get('parlay_builder.recommended_max_legs', 4)
    )

    # Initialize correlation analyzer
    corr_analyzer = CorrelationAnalyzer(
        strong_threshold=config.get('correlation.strong_correlation', 0.7),
        moderate_threshold=config.get('correlation.moderate_correlation', 0.4)
    )

    # Example: Create sample +EV legs
    # In practice, these would come from your EV scanner
    available_legs = [
        ParlayLeg(
            bet_id='leg1',
            sport='nfl',
            event='Chiefs vs Bills',
            outcome='chiefs_win',
            bookmaker='draftkings',
            odds=-110,
            true_probability=0.55,
            ev_percentage=3.2
        ),
        ParlayLeg(
            bet_id='leg2',
            sport='nfl',
            event='Chiefs vs Bills',
            outcome='total_over_52.5',
            bookmaker='fanduel',
            odds=105,
            true_probability=0.52,
            ev_percentage=2.8
        ),
        ParlayLeg(
            bet_id='leg3',
            sport='nfl',
            event='Chiefs vs Bills',
            outcome='mahomes_passing_yards_over_289.5',
            bookmaker='draftkings',
            odds=-110,
            true_probability=0.58,
            ev_percentage=4.5
        ),
        ParlayLeg(
            bet_id='leg4',
            sport='nfl',
            event='Cowboys vs Eagles',
            outcome='cowboys_cover_+3.5',
            bookmaker='caesars',
            odds=-105,
            true_probability=0.54,
            ev_percentage=2.1
        ),
    ]

    logger.info("="*60)
    logger.info("PARLAY BUILDER - OPTIMAL PARLAYS")
    logger.info("="*60)

    # Generate optimal parlays
    optimal_parlays = builder.generate_optimal_parlays(
        available_legs=available_legs,
        correlation_analyzer=corr_analyzer,
        top_n=5
    )

    # Display results
    for i, parlay in enumerate(optimal_parlays, 1):
        logger.info(f"\n--- Parlay #{i} ---")
        logger.info(f"Total Odds: {parlay.total_odds:+.0f}")
        logger.info(f"EV: +{parlay.total_ev_percentage:.2f}%")
        logger.info(f"Win Probability: {parlay.adjusted_probability*100:.1f}%")
        logger.info(f"Correlation Factor: {parlay.correlation_factor:.2f}")
        logger.info(f"Risk Rating: {parlay.risk_rating}")
        logger.info(f"Kelly Bet Size: {parlay.kelly_bet_size*100:.2f}% of bankroll")
        logger.info(f"\nLegs:")
        for leg in parlay.legs:
            logger.info(f"  • {leg.event} - {leg.outcome}")
            logger.info(f"    Odds: {leg.odds:+.0f} | EV: +{leg.ev_percentage:.1f}%")

    # Example: Build Same-Game Parlay
    logger.info("\n" + "="*60)
    logger.info("SAME-GAME PARLAY BUILDER")
    logger.info("="*60)

    # Filter legs from same game
    same_game_legs = [leg for leg in available_legs if 'Chiefs vs Bills' in leg.event]

    if len(same_game_legs) >= 2:
        sgp_parlays = builder.build_same_game_parlay(
            event_legs=same_game_legs,
            correlation_analyzer=corr_analyzer,
            optimize_for='ev'
        )

        for i, sgp in enumerate(sgp_parlays[:3], 1):
            logger.info(f"\n--- SGP #{i} ---")
            logger.info(f"Total Odds: {sgp.total_odds:+.0f}")
            logger.info(f"EV: +{sgp.total_ev_percentage:.2f}%")
            logger.info(f"Correlation: {sgp.correlation_factor:.2f}")
            logger.info(f"Legs: {len(sgp.legs)}")

    # Example: Correlation Suggestions
    logger.info("\n" + "="*60)
    logger.info("CORRELATION-BASED SUGGESTIONS")
    logger.info("="*60)

    base_leg = 'team_win'
    suggestions = corr_analyzer.suggest_correlated_legs(
        base_leg=base_leg,
        sport='nfl',
        positive_only=True
    )

    logger.info(f"\nIf you're betting on '{base_leg}', consider adding:")
    for suggestion in suggestions[:5]:
        logger.info(f"  • {suggestion['suggested_leg']}")
        logger.info(f"    Correlation: {suggestion['correlation']:.2f} ({suggestion['strength']})")

    # Example: Round Robin
    logger.info("\n" + "="*60)
    logger.info("ROUND ROBIN ANALYSIS")
    logger.info("="*60)

    rr_analysis = builder.calculate_round_robin(
        legs=available_legs,
        parlay_size=2,
        correlation_analyzer=corr_analyzer
    )

    logger.info(f"\nRound Robin (2-team parlays):")
    logger.info(f"Total Parlays: {rr_analysis['total_parlays']}")
    logger.info(f"Average EV: +{rr_analysis['average_ev']:.2f}%")
    logger.info(f"+EV Parlays: {rr_analysis['positive_ev_count']} ({rr_analysis['positive_ev_percentage']:.1f}%)")

    logger.info("\nTop 3 Round Robin Parlays:")
    for i, parlay in enumerate(rr_analysis['parlays'][:3], 1):
        logger.info(f"  {i}. EV: +{parlay.total_ev_percentage:.2f}% | Odds: {parlay.total_odds:+.0f}")


if __name__ == '__main__':
    main()
