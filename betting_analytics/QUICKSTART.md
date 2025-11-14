# Quick Start Guide

Get up and running with the Betting Analytics Stack in 5 minutes!

## Step 1: Install Dependencies

```bash
cd betting_analytics
pip install -r requirements.txt
```

## Step 2: Configure API Key

Edit `config/config.yaml` and add your Odds API key:

```yaml
odds_api:
  api_key: "bbf16f980aca8b22f65f5d963708ba08"  # Your key is already here!
```

## Step 3: Run Your First Scan

### Option A: Use the Main Application

```bash
python main.py --mode scan --sport americanfootball_nfl
```

This will scan NFL games for +EV opportunities.

### Option B: Run Example Scripts

```bash
# Scan for +EV bets
cd examples
python example_ev_scanner.py

# Build optimal parlays
python example_parlay_builder.py

# Calculate hedges
python example_hedge_calculator.py

# Live monitoring (demo mode)
python example_live_monitor.py --demo
```

## Step 4: Interactive Dashboard

Launch the interactive dashboard:

```bash
python main.py --mode dashboard
```

Then select from the menu:
1. Scan for +EV opportunities
2. Build optimal parlays
3. Calculate hedge scenarios
4. Start live monitoring
5. Show correlation suggestions
6. Exit

## Common Use Cases

### Use Case 1: Find +EV Bets Before Gameday

```bash
python main.py --mode scan --sport americanfootball_nfl
```

Look for bets with:
- **EV > 3%**: High priority
- **Kelly > 2%**: Optimal bet size
- **Sharp book consensus**: More reliable

### Use Case 2: Build a Same-Game Parlay

```python
from betting_analytics import ParlayBuilder, CorrelationAnalyzer

builder = ParlayBuilder()
analyzer = CorrelationAnalyzer()

# Add your +EV legs
# Builder will optimize for correlation
sgp_parlays = builder.build_same_game_parlay(
    event_legs=your_legs,
    correlation_analyzer=analyzer
)
```

### Use Case 3: Hedge a Winning Parlay

```python
from betting_analytics import HedgeCalculator

hedge_calc = HedgeCalculator()

# Your parlay: $100 at +800, last leg tonight
hedge = hedge_calc.calculate_full_hedge(
    original_bet=100,
    original_odds=800,
    hedge_odds=-110  # Current odds
)

print(f"Bet ${hedge.hedge_amount:.2f} to guarantee ${hedge.guaranteed_profit:.2f}")
```

### Use Case 4: Monitor Live Odds

```bash
python main.py --mode monitor --sport basketball_nba
```

Get real-time alerts for:
- +EV opportunities (> 3%)
- Line movements (> 1.5 points)
- Hedge opportunities
- Arbitrage opportunities

## Understanding the Output

### +EV Scanner Output

```
✓ +EV Found!
  Bookmaker: draftkings
  Odds: -105
  EV: +3.2%              # Your expected edge
  True Prob: 55.0%       # Real win probability
  Kelly: 2.8%            # Recommended bet size
```

**What this means:**
- This bet has a 3.2% edge over the bookmaker
- Your true probability of winning is 55%
- Optimal bet size is 2.8% of your bankroll

### Parlay Builder Output

```
Parlay #1:
  Legs: 3
  Total Odds: +285
  EV: +4.5%
  Win Prob: 28.3%
  Risk: MEDIUM
  Kelly: 1.8%
```

**What this means:**
- 3-leg parlay with +285 total odds
- Still has positive EV of 4.5%
- 28.3% chance to win
- Recommended bet: 1.8% of bankroll

### Hedge Calculator Output

```
Hedge Amount: $432.70
Guaranteed Profit: $127.50
Profit %: 25.5%
Recommended: YES ✓
```

**What this means:**
- Bet $432.70 on the opposite side
- Lock in $127.50 profit regardless of outcome
- 25.5% ROI on your original bet

## Tips for Success

### 1. Start Small
- Begin with minimum bets
- Validate the edge over time
- Track your results

### 2. Use Kelly Criterion
- The tool calculates optimal bet sizes
- Use fractional Kelly (1/4 or 1/2)
- Never bet more than 5% of bankroll

### 3. Focus on Quality
- Prefer 3%+ EV opportunities
- Check sharp book consensus
- Avoid heavy juice

### 4. Manage Your Bankroll
```python
# Example bankroll allocation
bankroll = 1000

# +EV bet with 2.5% Kelly
bet_size = bankroll * 0.025 * 0.25  # Quarter Kelly
bet_size = min(bet_size, bankroll * 0.05)  # Cap at 5%
```

### 5. Track API Usage
```python
usage = api_client.get_usage()
print(f"Requests remaining: {usage['requests_remaining']}")
```

Free tier = 500 requests/month

## Common Issues

### "No +EV found"
- Markets are efficient; +EV is rare
- Try different sports or times
- Lower your minimum EV threshold

### "API rate limit"
- Check remaining requests
- Use caching (enabled by default)
- Upgrade to paid tier if needed

### "Not enough legs for parlay"
- Need at least 2 +EV legs
- Scan more games
- Lower minimum leg EV

## Next Steps

1. **Read the full README** - Comprehensive documentation
2. **Review examples** - Learn advanced features
3. **Customize config** - Adjust to your preferences
4. **Start tracking** - Log your bets and results
5. **Scale up** - Increase bet sizes as you validate edge

## Keyboard Shortcuts

### Interactive Dashboard
- `1` - Scan +EV
- `2` - Build parlays
- `3` - Calculate hedges
- `4` - Live monitor
- `5` - Correlations
- `6` - Exit

### Live Monitor
- `Ctrl+C` - Stop monitoring and show summary

## Sample Workflow

### Sunday Morning NFL Betting

```bash
# 1. Scan for +EV opportunities
python main.py --mode scan --sport americanfootball_nfl

# 2. Build optimal parlays from +EV legs
python main.py --mode parlay

# 3. Start live monitoring during games
python main.py --mode monitor
```

### In-Game Hedging

```python
# You have a parlay going well
# Use hedge calculator to lock in profit

from betting_analytics import HedgeCalculator

hedge_calc = HedgeCalculator()

# Calculate hedge for your parlay
hedge = hedge_calc.calculate_full_hedge(
    original_bet=50,
    original_odds=1200,
    hedge_odds=-110
)

if hedge.recommended:
    print(f"HEDGE NOW: ${hedge.hedge_amount:.2f}")
    print(f"Guaranteed: ${hedge.guaranteed_profit:.2f}")
```

## Resources

- **The Odds API**: https://the-odds-api.com/
- **Full Documentation**: See README.md
- **Examples**: See examples/ directory
- **Configuration**: Edit config/config.yaml

## Support

Questions? Check:
1. README.md for detailed docs
2. Examples for code samples
3. Configuration file for settings
4. Logs for error messages

---

**You're ready to start!** 🚀

Remember: This tool helps you find edges, but gambling has variance. Bet responsibly, manage your bankroll, and track results to validate your strategy.
