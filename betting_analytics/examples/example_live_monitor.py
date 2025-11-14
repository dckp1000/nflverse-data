"""
Example: Live Odds Monitor
Real-time monitoring of odds changes and +EV opportunities.
"""

import sys
sys.path.insert(0, '..')

from betting_analytics import (
    OddsAPIClient,
    EVCalculator,
    HedgeCalculator,
    LiveOddsMonitor,
    console_alert_handler,
    config
)
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def custom_alert_handler(alert):
    """Custom alert handler with priority-based formatting."""

    if alert.priority == 'high':
        symbol = '🚨'
        border = '='
    elif alert.priority == 'medium':
        symbol = '⚠️'
        border = '-'
    else:
        symbol = 'ℹ️'
        border = '·'

    print(f"\n{border*60}")
    print(f"{symbol} [{alert.alert_type.upper()}] {alert.message}")
    print(f"Time: {alert.timestamp.strftime('%H:%M:%S')}")

    # Display specific data based on alert type
    if alert.alert_type == 'ev':
        print(f"Bookmaker: {alert.data['bookmaker']}")
        print(f"Odds: {alert.data['odds']:+.0f}")
        print(f"EV: +{alert.data['ev_percentage']:.2f}%")
        print(f"Kelly: {alert.data['kelly_fraction']*100:.2f}% of bankroll")

    elif alert.alert_type == 'hedge_opportunity':
        print(f"Hedge Amount: ${alert.data['hedge_amount']:.2f}")
        print(f"Guaranteed Profit: ${alert.data['guaranteed_profit']:.2f}")
        print(f"Profit %: {alert.data['profit_percentage']:.1f}%")

    elif alert.alert_type in ['line_movement', 'odds_movement']:
        print(f"Market: {alert.data['market']}")
        print(f"Bookmaker: {alert.data['bookmaker']}")
        if 'previous_odds' in alert.data:
            print(f"Previous: {alert.data['previous_odds']:+.0f}")
            print(f"Current: {alert.data['current_odds']:+.0f}")
        if 'movement' in alert.data:
            print(f"Movement: {alert.data['movement']}")

    print(f"{border*60}\n")


def main():
    """Run live odds monitoring."""

    logger.info("="*60)
    logger.info("LIVE ODDS MONITOR")
    logger.info("="*60)

    # Initialize components
    api_client = OddsAPIClient(
        api_key=config.odds_api_key,
        base_url=config.odds_api_base_url
    )

    ev_calc = EVCalculator(
        sharp_books=config.sharp_books,
        min_edge=config.min_edge_percentage
    )

    hedge_calc = HedgeCalculator(
        min_profit_percentage=config.get('hedge.min_hedge_profit_percentage', 10.0)
    )

    # Initialize monitor
    monitor = LiveOddsMonitor(
        odds_api_client=api_client,
        ev_calculator=ev_calc,
        hedge_calculator=hedge_calc,
        refresh_interval=config.get('monitoring.live_odds_refresh', 30),
        ev_threshold=config.get('monitoring.alert_thresholds.ev_threshold', 3.0),
        line_movement_threshold=config.get('monitoring.alert_thresholds.line_movement', 1.5),
        odds_movement_threshold=config.get('monitoring.alert_thresholds.odds_movement', 20)
    )

    # Add alert handlers
    monitor.add_alert_callback(custom_alert_handler)

    # Example: Monitor specific sports
    sports_to_monitor = [
        'americanfootball_nfl',
        'basketball_nba'
    ]

    logger.info(f"\nMonitoring sports: {', '.join(sports_to_monitor)}")
    logger.info(f"Refresh interval: {monitor.refresh_interval} seconds")
    logger.info(f"Alert thresholds:")
    logger.info(f"  - EV: {monitor.ev_threshold}%")
    logger.info(f"  - Line Movement: {monitor.line_movement_threshold} points")
    logger.info(f"  - Odds Movement: {monitor.odds_movement_threshold} points")
    logger.info("\nPress Ctrl+C to stop monitoring\n")

    try:
        # Start monitoring (this will run indefinitely)
        monitor.start_monitoring(sports=sports_to_monitor)

    except KeyboardInterrupt:
        logger.info("\n\nStopping monitor...")
        monitor.stop_monitoring()

        # Display summary
        logger.info("\n" + "="*60)
        logger.info("MONITORING SUMMARY")
        logger.info("="*60)

        # Recent alerts
        recent_alerts = monitor.get_recent_alerts(minutes=60)
        logger.info(f"\nTotal Alerts (last hour): {len(recent_alerts)}")

        # Breakdown by type
        alert_types = {}
        for alert in recent_alerts:
            alert_types[alert.alert_type] = alert_types.get(alert.alert_type, 0) + 1

        if alert_types:
            logger.info("\nAlert Breakdown:")
            for alert_type, count in alert_types.items():
                logger.info(f"  {alert_type}: {count}")

        # High priority alerts
        high_priority = [a for a in recent_alerts if a.priority == 'high']
        if high_priority:
            logger.info(f"\nHigh Priority Alerts: {len(high_priority)}")
            for alert in high_priority[:5]:
                logger.info(f"  - {alert.message}")

        # Recent movements
        recent_movements = monitor.get_recent_movements(minutes=60)
        if recent_movements:
            logger.info(f"\nSignificant Line Movements: {len(recent_movements)}")
            for movement in recent_movements[:5]:
                logger.info(f"  - {movement.event} {movement.market}: {movement.movement} points")

        # API usage
        usage = api_client.get_usage()
        logger.info(f"\nAPI Requests Remaining: {usage['requests_remaining']}")


def demo_mode():
    """Demo mode with simulated alerts."""

    logger.info("="*60)
    logger.info("LIVE MONITOR - DEMO MODE")
    logger.info("="*60)
    logger.info("\nSimulating various alert types...\n")

    from betting_analytics import Alert
    from datetime import datetime

    # Simulate different alert types
    alerts = [
        Alert(
            alert_type='ev',
            priority='high',
            message="+5.2% EV on Chiefs vs Bills - ML @ DraftKings",
            data={
                'event': 'Chiefs vs Bills',
                'market': 'h2h',
                'bookmaker': 'draftkings',
                'odds': -105,
                'ev_percentage': 5.2,
                'true_probability': 0.55,
                'kelly_fraction': 0.032
            },
            timestamp=datetime.now()
        ),
        Alert(
            alert_type='line_movement',
            priority='medium',
            message="Line moved 2.5 points on Cowboys vs Eagles - Spread",
            data={
                'event': 'Cowboys vs Eagles',
                'market': 'spread',
                'bookmaker': 'fanduel',
                'previous_line': -3.5,
                'current_line': -6.0,
                'movement': 2.5
            },
            timestamp=datetime.now()
        ),
        Alert(
            alert_type='hedge_opportunity',
            priority='high',
            message="Hedge opportunity: $127.50 profit (25.5%) on Parlay #1234",
            data={
                'event': 'Live Parlay',
                'original_bet': 100,
                'original_odds': 800,
                'hedge_odds': -110,
                'hedge_amount': 432.70,
                'guaranteed_profit': 127.50,
                'profit_percentage': 25.5
            },
            timestamp=datetime.now()
        ),
        Alert(
            alert_type='odds_movement',
            priority='medium',
            message="Odds moved 35 points on Lakers vs Warriors - ML",
            data={
                'event': 'Lakers vs Warriors',
                'market': 'h2h',
                'bookmaker': 'betmgm',
                'previous_odds': -120,
                'current_odds': -155,
                'movement': 35
            },
            timestamp=datetime.now()
        )
    ]

    for alert in alerts:
        custom_alert_handler(alert)
        time.sleep(2)

    logger.info("\nDemo complete!")


if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--demo':
        demo_mode()
    else:
        main()
