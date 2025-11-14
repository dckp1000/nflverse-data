"""
Example: +EV Scanner
Scan for positive expected value bets across multiple sportsbooks.
"""

import sys
sys.path.insert(0, '..')

from betting_analytics import OddsAPIClient, EVCalculator, OddsData, config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Scan for +EV opportunities."""

    # Initialize API client
    api_client = OddsAPIClient(
        api_key=config.odds_api_key,
        base_url=config.odds_api_base_url
    )

    # Initialize EV calculator
    ev_calc = EVCalculator(
        sharp_books=config.sharp_books,
        min_edge=config.min_edge_percentage
    )

    # Fetch odds for NFL
    logger.info("Fetching NFL odds...")
    sport = 'americanfootball_nfl'

    try:
        odds_data = api_client.get_odds(
            sport=sport,
            regions='us',
            markets='h2h,spreads,totals'
        )

        logger.info(f"Found {len(odds_data)} events")

        # Process each event
        for event in odds_data[:5]:  # Limit to first 5 for example
            event_name = f"{event['home_team']} vs {event['away_team']}"
            logger.info(f"\nAnalyzing: {event_name}")

            # Process each market
            for bookmaker_data in event.get('bookmakers', []):
                bookmaker = bookmaker_data['key']

                for market in bookmaker_data.get('markets', []):
                    market_key = market['key']

                    if market_key == 'h2h':
                        # Moneyline analysis
                        logger.info(f"\n  {market_key.upper()} Market:")

                        # Collect all odds for this market
                        all_bookmaker_odds = []

                        for bm_data in event['bookmakers']:
                            for mkt in bm_data['markets']:
                                if mkt['key'] == market_key:
                                    for outcome in mkt['outcomes']:
                                        # Convert decimal to American
                                        decimal_odds = outcome['price']
                                        if decimal_odds >= 2.0:
                                            american_odds = (decimal_odds - 1) * 100
                                        else:
                                            american_odds = -100 / (decimal_odds - 1)

                                        all_bookmaker_odds.append(OddsData(
                                            bookmaker=bm_data['key'],
                                            odds=american_odds,
                                            market_type=market_key
                                        ))

                        # Scan for +EV
                        if all_bookmaker_odds:
                            ev_results = ev_calc.scan_for_ev(
                                all_odds=all_bookmaker_odds,
                                side='home',
                                method='multiplicative'
                            )

                            # Display results
                            for ev_result in ev_results:
                                logger.info(f"    ✓ +EV Found!")
                                logger.info(f"      Bookmaker: {ev_result.bookmaker}")
                                logger.info(f"      Odds: {ev_result.odds:+.0f}")
                                logger.info(f"      EV: +{ev_result.ev_percentage:.2f}%")
                                logger.info(f"      True Prob: {ev_result.true_probability*100:.1f}%")
                                logger.info(f"      Kelly: {ev_result.kelly_fraction*100:.2f}%")

    except Exception as e:
        logger.error(f"Error: {e}")

    # Display API usage
    usage = api_client.get_usage()
    logger.info(f"\nAPI Usage: {usage['requests_remaining']} requests remaining")


if __name__ == '__main__':
    main()
