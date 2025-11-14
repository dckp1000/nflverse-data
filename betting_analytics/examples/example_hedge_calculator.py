"""
Example: Hedge Calculator
Calculate optimal hedge bets for parlays and live bets.
"""

import sys
sys.path.insert(0, '..')

from betting_analytics import HedgeCalculator, config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Demonstrate hedge calculator functionality."""

    # Initialize hedge calculator
    hedge_calc = HedgeCalculator(
        min_profit_percentage=config.get('hedge.min_hedge_profit_percentage', 10.0)
    )

    logger.info("="*60)
    logger.info("HEDGE CALCULATOR EXAMPLES")
    logger.info("="*60)

    # Example 1: Full Hedge on Parlay
    logger.info("\n--- Example 1: Full Hedge on Parlay ---")
    logger.info("Scenario: You have a 4-leg parlay, 3 legs hit, last leg tonight")
    logger.info("Original bet: $50 at +1200 odds (potential payout: $650)")
    logger.info("Last leg: Chiefs -3.5 at -110")
    logger.info("Current live odds: Bills +3.5 at -105")

    original_bet = 50
    original_odds = 1200  # What the parlay would pay if it wins
    hedge_odds = -105  # Odds on the opposite side

    hedge = hedge_calc.calculate_full_hedge(
        original_bet=original_bet,
        original_odds=original_odds,
        hedge_odds=hedge_odds
    )

    logger.info(f"\nHedge Analysis:")
    logger.info(f"  Hedge Bet Amount: ${hedge.hedge_amount:.2f}")
    logger.info(f"  Guaranteed Profit: ${hedge.guaranteed_profit:.2f}")
    logger.info(f"  Profit Percentage: {hedge.profit_percentage:.1f}%")
    logger.info(f"  Recommended: {'YES' if hedge.recommended else 'NO'}")

    if hedge.recommended:
        logger.info(f"\n  💡 RECOMMENDATION:")
        logger.info(f"  Place ${hedge.hedge_amount:.2f} on Bills +3.5 at -105")
        logger.info(f"  You'll guarantee ${hedge.guaranteed_profit:.2f} profit either way!")

    # Example 2: Partial Hedges
    logger.info("\n--- Example 2: Partial Hedge Options ---")

    partial_hedges = hedge_calc.calculate_partial_hedges(
        original_bet=original_bet,
        original_odds=original_odds,
        hedge_odds=hedge_odds,
        percentages=[25, 50, 75, 100]
    )

    logger.info("\nPartial Hedge Scenarios:")
    for option in partial_hedges:
        logger.info(f"\n  {option['hedge_percentage']}% Hedge:")
        logger.info(f"    Hedge Amount: ${option['hedge_amount']:.2f}")
        logger.info(f"    Profit if Original Wins: ${option['profit_if_original_wins']:.2f}")
        logger.info(f"    Profit if Hedge Wins: ${option['profit_if_hedge_wins']:.2f}")

    # Example 3: Live Hedge During Game
    logger.info("\n--- Example 3: Live Hedge Opportunity ---")
    logger.info("Scenario: Live bet on Chiefs -7.5 at halftime for $100")
    logger.info("Chiefs now up by 14 points in 3rd quarter")
    logger.info("Live odds now: Chiefs -14.5 at -110")

    live_hedge = hedge_calc.calculate_full_hedge(
        original_bet=100,
        original_odds=-110,
        hedge_odds=-110  # Opposite side
    )

    logger.info(f"\nLive Hedge Analysis:")
    logger.info(f"  Guaranteed Profit Available: ${live_hedge.guaranteed_profit:.2f}")
    logger.info(f"  Should Hedge: {'YES' if live_hedge.recommended else 'NO'}")

    # Example 4: Middle Opportunity
    logger.info("\n--- Example 4: Middle Opportunity ---")
    logger.info("Scenario: You bet Chiefs -2.5, line moved to Chiefs -4.5")

    middle = hedge_calc.middle_opportunity(
        bet_a_odds=-110,
        bet_a_line=-2.5,
        bet_b_odds=-110,
        bet_b_line=-4.5,
        stake=100
    )

    if middle['middle_exists']:
        logger.info(f"\n  Middle Window: {middle['middle_range']}")
        logger.info(f"  Total Risk: ${middle['total_risk']:.2f}")
        logger.info(f"  Profit if Middle Hits: ${middle['profit_if_middle']:.2f}")
        logger.info(f"  Loss if Miss: ${middle['loss_if_miss']:.2f}")
        logger.info(f"  Profit %: {middle['profit_percentage']:.1f}%")

    # Example 5: Arbitrage
    logger.info("\n--- Example 5: Arbitrage Detection ---")
    logger.info("Scenario: Different odds across sportsbooks")
    logger.info("  Book A: Team A at +150")
    logger.info("  Book B: Team B at +120")

    arb = hedge_calc.arbitrage_calculator(
        odds_a=150,
        odds_b=120,
        total_stake=1000
    )

    if arb['arbitrage_exists']:
        logger.info(f"\n  ✓ ARBITRAGE OPPORTUNITY FOUND!")
        logger.info(f"  Bet on Team A: ${arb['stake_on_a']:.2f}")
        logger.info(f"  Bet on Team B: ${arb['stake_on_b']:.2f}")
        logger.info(f"  Guaranteed Profit: ${arb['guaranteed_profit']:.2f}")
        logger.info(f"  ROI: {arb['profit_percentage']:.2f}%")
    else:
        logger.info(f"\n  No arbitrage opportunity")
        logger.info(f"  Reason: {arb['reason']}")

    # Example 6: Cash Out Calculator
    logger.info("\n--- Example 6: Cash Out Calculator ---")
    logger.info("Scenario: Original bet $100 at +300, now offered cash out")

    cash_out = hedge_calc.cash_out_calculator(
        original_bet=100,
        original_odds=300,
        current_odds=-150,  # If you were to bet it now
        completed_probability=0.7  # Estimated 70% chance to win
    )

    logger.info(f"\n  Original Bet: ${cash_out['original_bet']:.2f}")
    logger.info(f"  Potential Payout: ${cash_out['potential_payout']:.2f}")
    logger.info(f"  Fair Cash Out Value: ${cash_out['fair_cash_out_value']:.2f}")
    logger.info(f"  Hedge Guaranteed Profit: ${cash_out['hedge_guaranteed_profit']:.2f}")
    logger.info(f"  Recommend Hedge: {'YES' if cash_out['recommend_hedge'] else 'NO'}")

    # Example 7: Multi-Book Hedge Comparison
    logger.info("\n--- Example 7: Multi-Book Hedge Comparison ---")
    logger.info("Scenario: Compare hedge options across multiple sportsbooks")

    books_and_odds = {
        'DraftKings': -105,
        'FanDuel': -108,
        'BetMGM': -110,
        'Caesars': -103
    }

    logger.info(f"\nOriginal Parlay: $100 at +800")
    logger.info(f"Comparing hedge options:\n")

    best_hedge = None
    best_profit = 0

    for book, odds in books_and_odds.items():
        hedge = hedge_calc.calculate_full_hedge(
            original_bet=100,
            original_odds=800,
            hedge_odds=odds
        )
        logger.info(f"  {book} ({odds:+}): Profit ${hedge.guaranteed_profit:.2f}")

        if hedge.guaranteed_profit > best_profit:
            best_profit = hedge.guaranteed_profit
            best_hedge = (book, odds, hedge)

    if best_hedge:
        book, odds, hedge = best_hedge
        logger.info(f"\n  🏆 BEST HEDGE: {book}")
        logger.info(f"  Bet ${hedge.hedge_amount:.2f} at {odds:+}")
        logger.info(f"  Guaranteed Profit: ${hedge.guaranteed_profit:.2f}")


if __name__ == '__main__':
    main()
