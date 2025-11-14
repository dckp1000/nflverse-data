"""
Main Betting Analytics Application
Integrated platform combining all betting analytics tools.
"""

import sys
import argparse
import logging
from datetime import datetime

from betting_analytics import (
    OddsAPIClient,
    EVCalculator,
    HedgeCalculator,
    CorrelationAnalyzer,
    ParlayBuilder,
    LiveOddsMonitor,
    ParlayLeg,
    OddsData,
    console_alert_handler,
    config
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BettingAnalyticsPlatform:
    """Main platform integrating all betting analytics tools."""

    def __init__(self):
        """Initialize the platform."""
        logger.info("Initializing Betting Analytics Platform...")

        # Initialize API client
        self.api_client = OddsAPIClient(
            api_key=config.odds_api_key,
            base_url=config.odds_api_base_url
        )

        # Initialize calculators
        self.ev_calc = EVCalculator(
            sharp_books=config.sharp_books,
            min_edge=config.min_edge_percentage
        )

        self.hedge_calc = HedgeCalculator(
            min_profit_percentage=config.get('hedge.min_hedge_profit_percentage', 10.0)
        )

        # Initialize models
        self.corr_analyzer = CorrelationAnalyzer(
            strong_threshold=config.get('correlation.strong_correlation', 0.7),
            moderate_threshold=config.get('correlation.moderate_correlation', 0.4)
        )

        self.parlay_builder = ParlayBuilder(
            min_leg_ev=config.get('parlay_builder.min_leg_ev', 1.0),
            max_legs=config.get('parlay_builder.max_legs', 12),
            recommended_max_legs=config.get('parlay_builder.recommended_max_legs', 4)
        )

        # Initialize monitor
        self.monitor = LiveOddsMonitor(
            odds_api_client=self.api_client,
            ev_calculator=self.ev_calc,
            hedge_calculator=self.hedge_calc,
            refresh_interval=config.get('monitoring.live_odds_refresh', 30)
        )

        logger.info("Platform initialized successfully!")

    def scan_ev_opportunities(self, sport: str = 'americanfootball_nfl'):
        """Scan for +EV opportunities.

        Args:
            sport: Sport to scan
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"SCANNING FOR +EV OPPORTUNITIES: {sport}")
        logger.info(f"{'='*60}\n")

        try:
            # Fetch odds
            odds_data = self.api_client.get_odds(
                sport=sport,
                regions='us',
                markets='h2h,spreads,totals'
            )

            logger.info(f"Fetched odds for {len(odds_data)} events")

            ev_opportunities = []

            # Analyze each event
            for event in odds_data[:10]:  # Limit for demo
                event_name = f"{event['home_team']} vs {event['away_team']}"

                # Collect odds for each market
                for market_type in ['h2h', 'spreads', 'totals']:
                    market_odds = []

                    for bookmaker in event.get('bookmakers', []):
                        for market in bookmaker.get('markets', []):
                            if market['key'] == market_type:
                                for outcome in market['outcomes']:
                                    decimal_odds = outcome['price']
                                    american_odds = (
                                        (decimal_odds - 1) * 100 if decimal_odds >= 2.0
                                        else -100 / (decimal_odds - 1)
                                    )

                                    market_odds.append(OddsData(
                                        bookmaker=bookmaker['key'],
                                        odds=american_odds,
                                        line=outcome.get('point'),
                                        market_type=market_type
                                    ))

                    # Scan for +EV
                    if market_odds:
                        ev_results = self.ev_calc.scan_for_ev(market_odds, 'home')

                        for ev_result in ev_results:
                            ev_opportunities.append({
                                'event': event_name,
                                'market': market_type,
                                'result': ev_result
                            })

            # Display top opportunities
            logger.info(f"\nFound {len(ev_opportunities)} +EV opportunities")
            logger.info(f"\nTop 10 +EV Bets:")

            ev_opportunities.sort(key=lambda x: x['result'].ev_percentage, reverse=True)

            for i, opp in enumerate(ev_opportunities[:10], 1):
                result = opp['result']
                logger.info(f"\n{i}. {opp['event']} - {opp['market']}")
                logger.info(f"   Book: {result.bookmaker}")
                logger.info(f"   Odds: {result.odds:+.0f}")
                logger.info(f"   EV: +{result.ev_percentage:.2f}%")
                logger.info(f"   Kelly: {result.kelly_fraction*100:.2f}%")

            return ev_opportunities

        except Exception as e:
            logger.error(f"Error scanning for +EV: {e}")
            return []

    def build_optimal_parlays(self, ev_opportunities: list):
        """Build optimal parlays from +EV opportunities.

        Args:
            ev_opportunities: List of +EV opportunities
        """
        logger.info(f"\n{'='*60}")
        logger.info("BUILDING OPTIMAL PARLAYS")
        logger.info(f"{'='*60}\n")

        # Convert to ParlayLeg objects
        legs = []
        for opp in ev_opportunities:
            result = opp['result']
            legs.append(ParlayLeg(
                bet_id=f"{opp['event']}_{opp['market']}",
                sport='nfl',
                event=opp['event'],
                outcome=opp['market'],
                bookmaker=result.bookmaker,
                odds=result.odds,
                true_probability=result.true_probability,
                ev_percentage=result.ev_percentage
            ))

        if len(legs) < 2:
            logger.warning("Need at least 2 +EV legs to build parlays")
            return []

        # Generate optimal parlays
        optimal_parlays = self.parlay_builder.generate_optimal_parlays(
            available_legs=legs,
            correlation_analyzer=self.corr_analyzer,
            top_n=10
        )

        logger.info(f"Generated {len(optimal_parlays)} optimal parlays\n")

        # Display top parlays
        for i, parlay in enumerate(optimal_parlays[:5], 1):
            logger.info(f"\nParlay #{i}:")
            logger.info(f"  Legs: {len(parlay.legs)}")
            logger.info(f"  Total Odds: {parlay.total_odds:+.0f}")
            logger.info(f"  EV: +{parlay.total_ev_percentage:.2f}%")
            logger.info(f"  Win Prob: {parlay.adjusted_probability*100:.1f}%")
            logger.info(f"  Risk: {parlay.risk_rating}")
            logger.info(f"  Kelly: {parlay.kelly_bet_size*100:.2f}%")

            logger.info(f"  Legs:")
            for leg in parlay.legs:
                logger.info(f"    • {leg.event} - {leg.outcome}")

        return optimal_parlays

    def calculate_hedge_scenarios(self):
        """Demonstrate hedge calculation scenarios."""
        logger.info(f"\n{'='*60}")
        logger.info("HEDGE CALCULATOR")
        logger.info(f"{'='*60}\n")

        # Example scenarios
        scenarios = [
            {
                'name': 'Parlay Last Leg',
                'original_bet': 50,
                'original_odds': 1200,
                'hedge_odds': -110
            },
            {
                'name': 'Live Bet Hedge',
                'original_bet': 100,
                'original_odds': 200,
                'hedge_odds': -150
            }
        ]

        for scenario in scenarios:
            logger.info(f"\nScenario: {scenario['name']}")
            logger.info(f"Original Bet: ${scenario['original_bet']} at {scenario['original_odds']:+}")

            hedge = self.hedge_calc.calculate_full_hedge(
                original_bet=scenario['original_bet'],
                original_odds=scenario['original_odds'],
                hedge_odds=scenario['hedge_odds']
            )

            logger.info(f"\nHedge Analysis:")
            logger.info(f"  Hedge Amount: ${hedge.hedge_amount:.2f}")
            logger.info(f"  Guaranteed Profit: ${hedge.guaranteed_profit:.2f}")
            logger.info(f"  Profit %: {hedge.profit_percentage:.1f}%")
            logger.info(f"  Recommended: {'YES ✓' if hedge.recommended else 'NO ✗'}")

    def start_live_monitoring(self, sports: list):
        """Start live odds monitoring.

        Args:
            sports: List of sports to monitor
        """
        logger.info(f"\n{'='*60}")
        logger.info("LIVE ODDS MONITORING")
        logger.info(f"{'='*60}\n")

        logger.info(f"Monitoring: {', '.join(sports)}")
        logger.info(f"Refresh interval: {self.monitor.refresh_interval}s")
        logger.info("\nPress Ctrl+C to stop\n")

        # Add alert handler
        self.monitor.add_alert_callback(console_alert_handler)

        try:
            # Start monitoring
            self.monitor.start_monitoring(sports=sports)
        except KeyboardInterrupt:
            logger.info("\nStopping monitor...")
            self.monitor.stop_monitoring()

            # Show summary
            recent_alerts = self.monitor.get_recent_alerts(minutes=60)
            logger.info(f"\nTotal alerts (last hour): {len(recent_alerts)}")

    def show_dashboard(self):
        """Display analytics dashboard."""
        logger.info(f"\n{'='*60}")
        logger.info("BETTING ANALYTICS DASHBOARD")
        logger.info(f"{'='*60}\n")

        # API usage
        usage = self.api_client.get_usage()
        logger.info("API Status:")
        logger.info(f"  Requests Remaining: {usage['requests_remaining']}")
        logger.info(f"  Last Request: {usage['last_request_time']}")

        # Configuration
        logger.info("\nConfiguration:")
        logger.info(f"  Sharp Books: {config.sharp_books}")
        logger.info(f"  Min EV: {config.min_edge_percentage}%")
        logger.info(f"  Max Parlay Legs: {config.get('parlay_builder.max_legs')}")

        logger.info("\nAvailable Commands:")
        logger.info("  1. Scan for +EV opportunities")
        logger.info("  2. Build optimal parlays")
        logger.info("  3. Calculate hedge scenarios")
        logger.info("  4. Start live monitoring")
        logger.info("  5. Show correlation suggestions")
        logger.info("  6. Exit")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Betting Analytics Platform')
    parser.add_argument(
        '--mode',
        choices=['scan', 'parlay', 'hedge', 'monitor', 'dashboard'],
        default='dashboard',
        help='Operating mode'
    )
    parser.add_argument(
        '--sport',
        default='americanfootball_nfl',
        help='Sport to analyze'
    )

    args = parser.parse_args()

    # Initialize platform
    platform = BettingAnalyticsPlatform()

    # Execute based on mode
    if args.mode == 'scan':
        ev_opps = platform.scan_ev_opportunities(sport=args.sport)

    elif args.mode == 'parlay':
        ev_opps = platform.scan_ev_opportunities(sport=args.sport)
        platform.build_optimal_parlays(ev_opps)

    elif args.mode == 'hedge':
        platform.calculate_hedge_scenarios()

    elif args.mode == 'monitor':
        platform.start_live_monitoring(sports=[args.sport])

    else:  # dashboard
        platform.show_dashboard()

        # Interactive mode
        while True:
            try:
                choice = input("\nSelect option (1-6): ")

                if choice == '1':
                    platform.scan_ev_opportunities()
                elif choice == '2':
                    ev_opps = platform.scan_ev_opportunities()
                    platform.build_optimal_parlays(ev_opps)
                elif choice == '3':
                    platform.calculate_hedge_scenarios()
                elif choice == '4':
                    platform.start_live_monitoring([args.sport])
                elif choice == '5':
                    suggestions = platform.corr_analyzer.suggest_correlated_legs('team_win', 'nfl')
                    logger.info("\nCorrelated leg suggestions:")
                    for s in suggestions[:5]:
                        logger.info(f"  • {s['suggested_leg']} ({s['correlation']:.2f})")
                elif choice == '6':
                    logger.info("Exiting...")
                    break
                else:
                    logger.warning("Invalid choice")

            except KeyboardInterrupt:
                logger.info("\nExiting...")
                break


if __name__ == '__main__':
    main()
