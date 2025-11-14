# Betting Analytics Stack

An advanced betting analytics platform that provides sophisticated tools for sports betting analysis, including +EV detection, correlation-based parlay building, hedge calculation, and real-time odds monitoring.

## Features

### 🎯 Core Features

1. **+EV Calculator**
   - Devig odds using multiple methods (multiplicative, additive, power, Shin)
   - Compare soft book odds against sharp books (Pinnacle, Bookmaker, Circa)
   - Identify positive expected value opportunities
   - Calculate Kelly Criterion bet sizing

2. **Correlation Analyzer**
   - Analyze correlations between betting outcomes
   - Pre-loaded NFL and NBA correlation databases
   - Monte Carlo simulation for correlated parlays
   - Estimate sportsbook SGP markup
   - Suggest correlated parlay legs

3. **Advanced Parlay Builder**
   - Build optimized parlays with +EV detection
   - Same-Game Parlay (SGP) builder with correlation adjustment
   - Round robin calculator
   - Bankroll allocation optimizer
   - Risk assessment

4. **Hedge Calculator**
   - Full and partial hedge calculations
   - Live hedge opportunity detection
   - Middle opportunity finder
   - Arbitrage calculator
   - Cash-out value calculator

5. **Live Odds Monitor**
   - Real-time odds tracking across multiple sportsbooks
   - Automated +EV alerts
   - Line movement detection
   - Hedge opportunity alerts
   - Customizable alert thresholds

6. **The Odds API Integration**
   - Real-time odds from 40+ sportsbooks
   - Support for all major sports
   - Player props and alternate lines
   - Historical odds (with premium subscription)
   - Built-in rate limiting and caching

## Installation

### Prerequisites

- Python 3.8+
- The Odds API key (get one at https://the-odds-api.com/)

### Setup

1. **Clone the repository**
   ```bash
   cd betting_analytics
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure API key**

   Edit `config/config.yaml` and add your Odds API key:
   ```yaml
   odds_api:
     api_key: "your-api-key-here"
   ```

## Quick Start

### Example 1: Scan for +EV Bets

```python
from betting_analytics import OddsAPIClient, EVCalculator, OddsData, config

# Initialize
api_client = OddsAPIClient(api_key=config.odds_api_key)
ev_calc = EVCalculator(sharp_books=config.sharp_books)

# Fetch odds
odds_data = api_client.get_odds(sport='americanfootball_nfl')

# Scan for +EV
for event in odds_data:
    # Process and find +EV opportunities
    # (See examples/example_ev_scanner.py for full code)
```

### Example 2: Build Optimal Parlays

```python
from betting_analytics import ParlayBuilder, CorrelationAnalyzer, ParlayLeg

# Initialize
builder = ParlayBuilder(min_leg_ev=1.0)
analyzer = CorrelationAnalyzer()

# Create legs with +EV
legs = [
    ParlayLeg(
        bet_id='1',
        sport='nfl',
        event='Chiefs vs Bills',
        outcome='chiefs_win',
        bookmaker='draftkings',
        odds=-110,
        true_probability=0.55,
        ev_percentage=3.2
    ),
    # ... more legs
]

# Generate optimal parlays
optimal_parlays = builder.generate_optimal_parlays(
    available_legs=legs,
    correlation_analyzer=analyzer,
    top_n=10
)

for parlay in optimal_parlays:
    print(f"EV: +{parlay.total_ev_percentage:.2f}%")
    print(f"Odds: {parlay.total_odds:+.0f}")
```

### Example 3: Calculate Hedge

```python
from betting_analytics import HedgeCalculator

hedge_calc = HedgeCalculator()

# You have a parlay with $50 bet at +1200 odds
# Last leg is tonight, you want to hedge
hedge = hedge_calc.calculate_full_hedge(
    original_bet=50,
    original_odds=1200,
    hedge_odds=-105
)

print(f"Hedge Amount: ${hedge.hedge_amount:.2f}")
print(f"Guaranteed Profit: ${hedge.guaranteed_profit:.2f}")
```

### Example 4: Live Monitoring

```python
from betting_analytics import LiveOddsMonitor, console_alert_handler

# Initialize monitor
monitor = LiveOddsMonitor(
    odds_api_client=api_client,
    ev_calculator=ev_calc,
    ev_threshold=3.0
)

# Add alert handler
monitor.add_alert_callback(console_alert_handler)

# Start monitoring
monitor.start_monitoring(sports=['americanfootball_nfl'])
```

## Configuration

### config/config.yaml

The configuration file controls all aspects of the analytics stack:

```yaml
# API Settings
odds_api:
  api_key: "your-key"
  default_regions: ["us", "us2", "eu"]
  cache_duration: 300  # 5 minutes

# +EV Settings
ev_calculation:
  min_edge_percentage: 2.0  # Minimum 2% edge
  sharp_books: ["pinnacle", "bookmaker", "circa"]
  devig_method: "multiplicative"

# Parlay Settings
parlay_builder:
  max_legs: 12
  recommended_max_legs: 4
  min_leg_ev: 1.0

# Monitoring
monitoring:
  live_odds_refresh: 30  # seconds
  alert_thresholds:
    ev_threshold: 3.0
    line_movement: 1.5
    odds_movement: 20
```

## Examples

Comprehensive examples are provided in the `examples/` directory:

1. **example_ev_scanner.py** - Scan for +EV opportunities
2. **example_parlay_builder.py** - Build optimized parlays
3. **example_hedge_calculator.py** - Calculate hedges and arbitrage
4. **example_live_monitor.py** - Real-time odds monitoring

Run examples:
```bash
cd examples
python example_ev_scanner.py
python example_parlay_builder.py
python example_hedge_calculator.py
python example_live_monitor.py --demo  # Demo mode
```

## Advanced Features

### Devigging Methods

The EV calculator supports multiple devigging methods:

- **Multiplicative** (default): Simple and effective
- **Additive**: Alternative approach
- **Power**: More sophisticated
- **Shin**: Accounts for insider trading

### Correlation Analysis

The correlation analyzer includes:

- Pre-loaded correlation databases for NFL and NBA
- Monte Carlo simulation with correlation matrices
- SGP markup estimation
- Correlation-based leg suggestions

### Kelly Criterion

Automatic Kelly Criterion bet sizing with:

- Fractional Kelly (default: 0.25 = Quarter Kelly)
- Maximum bet limits (5% of bankroll)
- Portfolio optimization across multiple bets

## API Usage

### The Odds API

The stack uses The Odds API for real-time odds:

- **Free tier**: 500 requests/month
- **Paid tiers**: More requests + historical data
- **Rate limiting**: Automatic tracking
- **Caching**: Built-in 5-minute cache

Monitor your usage:
```python
usage = api_client.get_usage()
print(f"Requests remaining: {usage['requests_remaining']}")
```

## Architecture

```
betting_analytics/
├── api/                    # Odds API integration
│   └── odds_api_client.py
├── calculators/            # Core calculation engines
│   ├── ev_calculator.py
│   └── hedge_calculator.py
├── models/                 # Advanced models
│   ├── correlation_analyzer.py
│   └── parlay_builder.py
├── utils/                  # Utilities
│   └── live_monitor.py
├── config/                 # Configuration
│   └── config.yaml
├── examples/               # Example scripts
├── data/                   # Data storage
└── tests/                  # Unit tests
```

## Best Practices

### Bankroll Management

1. **Use Kelly Criterion** - But use fractional Kelly (1/4 or 1/2)
2. **Never bet more than 5%** of bankroll on single bet
3. **Diversify** across multiple +EV opportunities
4. **Track results** to validate your edge

### +EV Betting

1. **Minimum 2% edge** recommended
2. **Focus on sharp book** consensus for true odds
3. **Avoid heavy juice** (worse than -120)
4. **Sample size matters** - More data = better estimates

### Parlay Building

1. **Limit legs to 2-4** for optimal EV
2. **Account for correlation** in SGPs
3. **Prefer positive correlation** for higher hit rate
4. **Don't chase long shots** - stick to +EV

### Live Monitoring

1. **Set appropriate thresholds** to avoid alert fatigue
2. **Monitor API usage** to stay within limits
3. **Use caching** to reduce API calls
4. **Act quickly** on +EV opportunities

## Troubleshooting

### Common Issues

**API Rate Limits**
```python
# Check remaining requests
usage = api_client.get_usage()
if int(usage['requests_remaining']) < 10:
    print("Low on API requests!")
```

**No +EV Found**
- Check your sharp books configuration
- Verify minimum edge threshold isn't too high
- Ensure you're comparing similar markets

**Correlation Data Missing**
- The analyzer includes common correlations
- For custom correlations, use historical data
- Monte Carlo simulation works without pre-loaded data

## Responsible Gambling

⚠️ **Important Disclaimers**:

1. **No Guarantees** - +EV betting has variance; losing streaks happen
2. **Bankroll Management** - Never bet money you can't afford to lose
3. **Problem Gambling** - If you have a gambling problem, seek help
4. **Local Laws** - Ensure sports betting is legal in your jurisdiction
5. **Educational Purpose** - This tool is for educational/analytical purposes

Resources:
- National Council on Problem Gambling: 1-800-522-4700
- https://www.ncpgambling.org/

## Contributing

Contributions are welcome! Areas for improvement:

- Additional sports correlations
- Machine learning models for line prediction
- More devigging methods
- Enhanced visualization
- Additional sportsbook integrations

## License

See LICENSE.md for details.

## Acknowledgments

- **The Odds API** - For providing comprehensive odds data
- **OddsShopper, FTN Fantasy, Outlier.bet** - For inspiration on advanced features
- **Sharp bettors** - For methodology insights

## Support

For questions or issues:

1. Check the examples directory
2. Review configuration options
3. Verify API key and usage limits
4. Check logs for error messages

## Roadmap

### Planned Features

- [ ] Web dashboard UI
- [ ] Mobile app integration
- [ ] Machine learning models
- [ ] Historical performance tracking
- [ ] Discord/Telegram bot alerts
- [ ] Portfolio optimization
- [ ] Sportsbook bonus calculator
- [ ] Steam move detection

## Version History

### v1.0.0 (Current)
- Initial release
- +EV calculator with multiple devigging methods
- Correlation analyzer for SGPs
- Advanced parlay builder
- Hedge calculator with arbitrage detection
- Live odds monitoring
- The Odds API integration

---

**Happy Betting! 🎯**

*Remember: The house always has an edge in the long run. This tool helps you find spots where you might have an edge, but variance is real. Bet responsibly.*
