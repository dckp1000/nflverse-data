# Advanced Features Guide

Detailed guide to all advanced features of the Betting Analytics Stack.

## Table of Contents

1. [+EV Detection](#ev-detection)
2. [Devigging Methods](#devigging-methods)
3. [Correlation Analysis](#correlation-analysis)
4. [Parlay Optimization](#parlay-optimization)
5. [Hedge Strategies](#hedge-strategies)
6. [Live Monitoring](#live-monitoring)
7. [Kelly Criterion](#kelly-criterion)
8. [Arbitrage Detection](#arbitrage-detection)

---

## +EV Detection

### What is +EV?

**Expected Value (EV)** is the average amount you expect to win or lose per bet in the long run.

**Formula:**
```
EV = (True Probability × Decimal Odds) - 1
EV% = EV × 100
```

### How It Works

1. **Get Market Odds** from multiple sportsbooks
2. **Find Sharp Books** (Pinnacle, Bookmaker, Circa)
3. **Devig** sharp odds to find true probability
4. **Compare** soft books against true probability
5. **Identify +EV** where soft books offer better odds

### Example

```
Sharp Book (Pinnacle): Chiefs -110 (52.4% implied)
After devig: True probability = 50.0%

Soft Book (DraftKings): Chiefs -105
Implied probability: 51.2%

EV = (0.50 × 1.952) - 1 = -0.024 (-2.4%)  ❌ Negative EV

Soft Book (BetMGM): Chiefs +105
Implied probability: 48.8%

EV = (0.50 × 2.05) - 1 = +0.025 (+2.5%)  ✅ Positive EV!
```

### Configuration

```yaml
ev_calculation:
  min_edge_percentage: 2.0  # Minimum edge to flag
  sharp_books: ["pinnacle", "bookmaker", "circa"]
  devig_method: "multiplicative"
```

---

## Devigging Methods

### Why Devig?

Sportsbooks add **vig** (juice) to odds, making implied probabilities sum to > 100%. Devigging removes this to find true probabilities.

### 1. Multiplicative (Default)

**Best for:** Two-way markets (Moneyline, totals)

```python
prob_a_true = prob_a / (prob_a + prob_b)
prob_b_true = prob_b / (prob_a + prob_b)
```

**Example:**
```
Team A: -110 (52.4%)
Team B: -110 (52.4%)
Total: 104.8% (4.8% vig)

After devig:
Team A: 52.4% / 104.8% = 50.0%
Team B: 52.4% / 104.8% = 50.0%
```

### 2. Additive

**Best for:** Markets with unknown vig distribution

```python
overround = prob_a + prob_b - 1
prob_a_true = prob_a - (overround / 2)
prob_b_true = prob_b - (overround / 2)
```

### 3. Power Method

**Best for:** Three-way markets, more sophisticated

Uses power transformation to remove vig proportionally.

### 4. Shin Method

**Best for:** Markets with potential insider trading

Accounts for the possibility of informed bettors.

### Choosing a Method

```python
ev_calc = EVCalculator(devig_method='multiplicative')  # Default
ev_calc = EVCalculator(devig_method='power')  # More sophisticated
ev_calc = EVCalculator(devig_method='shin')  # Insider trading
```

---

## Correlation Analysis

### What is Correlation?

**Correlation** measures how two outcomes are related:
- **+1.0**: Perfect positive (if A happens, B always happens)
- **0.0**: Independent (A doesn't affect B)
- **-1.0**: Perfect negative (if A happens, B never happens)

### Why It Matters for Parlays

Sportsbooks **shade odds** on correlated parlays. Example:

```
Independent Parlay (2-leg):
  Leg 1: 50% × Leg 2: 50% = 25% win probability
  Fair odds: +300

Correlated Parlay (Chiefs win + Over):
  True probability: 35% (higher due to correlation)
  Sportsbook offers: +250 (37.5% implied)
  ❌ Negative EV despite individual +EV legs
```

### NFL Correlations

```python
# Strong Positive Correlations
team_win ↔ team_total_over: 0.65
qb_pass_yards ↔ wr_receiving_yards: 0.72
team_win ↔ cover_spread: 0.85

# Moderate Correlations
team_total_over ↔ game_total_over: 0.75
qb_pass_tds ↔ team_win: 0.68

# Negative Correlations
favorite_win ↔ game_total_under: 0.35
team_a_win ↔ team_b_win: -1.0
```

### Using Correlation Analysis

```python
from betting_analytics import CorrelationAnalyzer

analyzer = CorrelationAnalyzer()

# Get correlation between outcomes
correlation = analyzer.get_known_correlation(
    'team_win',
    'team_total_over',
    sport='nfl'
)  # Returns: 0.65

# Suggest correlated legs
suggestions = analyzer.suggest_correlated_legs(
    base_leg='qb_passing_yards_over',
    sport='nfl'
)
# Returns: ['wr_receiving_yards_over', 'team_total_over', ...]
```

### Monte Carlo Simulation

For complex correlation analysis:

```python
simulation = analyzer.monte_carlo_sgp_simulation(
    legs=[...],
    simulations=10000
)

print(f"Win probability: {simulation['win_probability']*100:.1f}%")
print(f"95% CI: {simulation['confidence_interval_95']}")
```

---

## Parlay Optimization

### The Problem

- Adding more legs increases total odds
- But decreases win probability exponentially
- And sportsbook adds more vig per leg

### The Solution

Build parlays that:
1. Use only +EV legs
2. Account for correlation
3. Optimize total EV (not just odds)
4. Maintain acceptable risk

### Optimal Parlay Builder

```python
from betting_analytics import ParlayBuilder

builder = ParlayBuilder(
    min_leg_ev=1.0,        # Each leg must be +1% EV
    max_legs=12,           # Hard limit
    recommended_max_legs=4 # For optimal EV
)

optimal_parlays = builder.generate_optimal_parlays(
    available_legs=ev_legs,
    correlation_analyzer=analyzer,
    top_n=10
)
```

### Same-Game Parlay (SGP)

```python
sgp_parlays = builder.build_same_game_parlay(
    event_legs=game_legs,
    correlation_analyzer=analyzer,
    optimize_for='ev'  # or 'correlation'
)
```

### Round Robin

Bet multiple smaller parlays instead of one big parlay:

```python
round_robin = builder.calculate_round_robin(
    legs=all_legs,
    parlay_size=2  # 2-leg parlays
)

print(f"Total parlays: {round_robin['total_parlays']}")
print(f"+EV parlays: {round_robin['positive_ev_count']}")
```

### Parlay EV Formula

```python
# Independent probability
independent_prob = leg1_prob × leg2_prob × leg3_prob

# Adjusted for correlation
adjusted_prob = independent_prob × (1 + correlation_factor × 0.2)

# Parlay EV
total_odds = leg1_odds × leg2_odds × leg3_odds
parlay_ev = (adjusted_prob × total_odds) - 1
```

---

## Hedge Strategies

### When to Hedge

**Hedge when:**
1. Guaranteed profit > 10% of original bet
2. Can't tolerate risk of losing
3. Live odds have moved significantly in your favor

**Don't hedge when:**
1. Guaranteed profit < 10%
2. You have bankroll for variance
3. Original bet still has +EV

### Full Hedge

Lock in guaranteed profit:

```python
hedge = hedge_calc.calculate_full_hedge(
    original_bet=100,
    original_odds=800,  # +800
    hedge_odds=-110
)

# Outcome 1: Original bet wins
# Win: $900, Lose hedge: $476 = $424 profit

# Outcome 2: Hedge wins
# Lose: $100, Win hedge: $433 = $333 profit

# ❌ Not equal! Need to hedge more for true guarantee
```

### Partial Hedge

Hedge portion of potential winnings:

```python
partial_hedges = hedge_calc.calculate_partial_hedges(
    original_bet=100,
    original_odds=800,
    hedge_odds=-110,
    percentages=[25, 50, 75, 100]
)

# 50% Hedge:
# If original wins: Higher profit
# If hedge wins: Some profit (not guaranteed)
```

### Live Hedging

During game, odds change:

```python
# You bet Chiefs -3.5 before game
# Chiefs now winning by 14 points
# Live odds: Chiefs -14.5

live_hedge = hedge_calc.calculate_full_hedge(
    original_bet=100,
    original_odds=-110,
    hedge_odds=-110  # Bet other team +14.5
)
```

### Middle Opportunity

Win both bets if result falls in middle:

```python
# You bet: Chiefs -2.5 at -110
# Line moved to: Chiefs -4.5
# Bet: Bills +4.5 at -110

middle = hedge_calc.middle_opportunity(
    bet_a_odds=-110,
    bet_a_line=-2.5,
    bet_b_odds=-110,
    bet_b_line=-4.5,
    stake=100
)

# Chiefs win by 3 or 4: WIN BOTH! 🎉
# Chiefs win by 5+: Win bet A, lose bet B (small profit)
# Chiefs win by 2-: Lose bet A, win bet B (small profit)
```

---

## Live Monitoring

### Real-Time Alerts

Monitor odds 24/7 and get instant alerts:

```python
monitor = LiveOddsMonitor(
    odds_api_client=api_client,
    ev_calculator=ev_calc,
    refresh_interval=30  # seconds
)

monitor.start_monitoring(sports=['americanfootball_nfl'])
```

### Alert Types

**1. +EV Alerts**
```
🚨 [EV] +5.2% EV on Chiefs vs Bills - ML @ DraftKings
Odds: -105
Kelly: 3.2% of bankroll
```

**2. Line Movement**
```
⚠️ [LINE_MOVEMENT] Line moved 2.5 points on Cowboys vs Eagles
Previous: -3.5
Current: -6.0
Movement: 2.5 points
```

**3. Hedge Opportunities**
```
🚨 [HEDGE] $127.50 guaranteed profit on Parlay #1234
Hedge Amount: $432.70
Profit %: 25.5%
```

**4. Odds Movement**
```
⚠️ [ODDS_MOVEMENT] Odds moved 35 points on Lakers vs Warriors
Previous: -120
Current: -155
```

### Custom Alert Handlers

```python
def email_alert_handler(alert):
    """Send email on high-priority alerts."""
    if alert.priority == 'high':
        send_email(
            subject=f"[BETTING] {alert.alert_type}",
            body=alert.message
        )

monitor.add_alert_callback(email_alert_handler)
```

### Steam Moves

**Steam move** = Sudden line movement across all books

```python
# Monitor multiple books
# If line moves 1.5+ points within 5 minutes on 3+ books
# = Steam move (sharp money)
```

---

## Kelly Criterion

### What is Kelly Criterion?

**Kelly Criterion** calculates optimal bet size to maximize long-term growth.

**Formula:**
```
Kelly % = (p × d - 1) / (d - 1)

where:
  p = true win probability
  d = decimal odds
```

### Example

```
True probability: 55%
Odds: -110 (1.909 decimal)

Kelly = (0.55 × 1.909 - 1) / (1.909 - 1)
Kelly = (1.05 - 1) / 0.909
Kelly = 0.055 = 5.5% of bankroll
```

### Fractional Kelly

**Full Kelly** is aggressive. Use **fractional Kelly**:

```python
# Quarter Kelly (recommended)
bet_size = kelly * 0.25

# Half Kelly
bet_size = kelly * 0.5

# Always cap at 5%
bet_size = min(bet_size, 0.05)
```

### Bankroll Allocation

```python
bankroll = 1000  # $1000 bankroll

# Multiple +EV bets
bet1_kelly = 0.032  # 3.2%
bet2_kelly = 0.028  # 2.8%
bet3_kelly = 0.041  # 4.1%

# Use quarter Kelly
bet1_size = bankroll * bet1_kelly * 0.25 = $8.00
bet2_size = bankroll * bet2_kelly * 0.25 = $7.00
bet3_size = bankroll * bet3_kelly * 0.25 = $10.25
```

### Risk Management

```python
# NEVER do this:
bet_size = bankroll * full_kelly  # ❌ Too risky

# DO this:
quarter_kelly = kelly * 0.25
bet_size = min(quarter_kelly * bankroll, bankroll * 0.05)
```

---

## Arbitrage Detection

### What is Arbitrage?

**Arbitrage** (arb) = Bet both sides of a market and guarantee profit.

**Requires:** Different odds across books such that implied probabilities sum to < 100%

### Example

```
Book A: Team A at +150 (40% implied)
Book B: Team B at +180 (35.7% implied)
Total: 75.7% < 100% ✅ Arbitrage exists!
```

### Calculating Arb

```python
arb = hedge_calc.arbitrage_calculator(
    odds_a=150,
    odds_b=180,
    total_stake=1000
)

# Results:
Bet on A: $583.33
Bet on B: $416.67
Guaranteed profit: $66.67
ROI: 6.67%
```

### Finding Arbs

```python
# Scan multiple books for same market
books = {
    'draftkings': 150,
    'fanduel': 165,
    'betmgm': 140,
    'caesars': 180  # ✅ Best odd
}

# Compare all combinations
# Look for implied_prob_sum < 100%
```

### Arb Limitations

1. **Account limits** - Books limit sharp bettors
2. **Line changes** - Odds move while placing bets
3. **Max bets** - Can't always bet full amount
4. **Promo restrictions** - Some books exclude arbs from promos

---

## Best Practices

### 1. Bankroll Management

```python
# Conservative
bet_size = kelly * 0.25 * bankroll
max_bet = min(bet_size, bankroll * 0.03)

# Moderate
bet_size = kelly * 0.5 * bankroll
max_bet = min(bet_size, bankroll * 0.05)

# Never
bet_size = kelly * 1.0 * bankroll  # ❌ Too risky
```

### 2. Record Keeping

```python
# Track every bet
{
    'date': '2024-01-15',
    'sport': 'nfl',
    'bet': 'Chiefs -3.5',
    'odds': -110,
    'stake': 50,
    'ev': 3.2,
    'kelly': 2.8,
    'result': 'win',
    'profit': 45.45
}
```

### 3. Validation Period

- Start with **minimum bets** for 100+ bets
- Track **CLV** (Closing Line Value)
- Verify **actual ROI** matches expected EV
- Scale up once validated

### 4. Multiple Books

- Use **5-10 sportsbooks**
- Shop lines for best odds
- Take advantage of **promotions**
- Maintain **good standing** (no limit/ban)

### 5. Timing

- **Early lines** often softer (more +EV)
- **Closing line** is sharpest
- **Live betting** creates more opportunities
- **Avoid** betting right after sharp move

---

## Advanced Strategies

### Correlation Arbitrage

Find mispriced SGPs using correlation:

```python
# Book offers: Chiefs win + Over at +300
# True probability (with correlation): 28%
# Implied probability: 25%
# = +12% EV!
```

### Steam Chasing

Follow sharp money:

```python
# Line opens: -3.5
# Moves to: -5.5 (steam move)
# Bet: +5.5 (line will continue moving)
# Close at: -6.5
# = +1 point of CLV
```

### Hedge Optimization

Optimize when to hedge:

```python
# Compare:
expected_value = probability × payout
hedge_value = guaranteed_profit

if hedge_value > expected_value * 0.8:
    # Hedge (lock in >= 80% of EV)
else:
    # Let it ride (EV > hedge value)
```

---

## Glossary

- **+EV**: Positive Expected Value (profitable long-term)
- **CLV**: Closing Line Value (compare your bet to closing line)
- **Devig**: Remove bookmaker vig to find true probability
- **Edge**: Your advantage over the bookmaker (EV percentage)
- **Kelly**: Optimal bet size formula
- **Middle**: Bet both sides with a gap (win both if result in gap)
- **SGP**: Same Game Parlay
- **Sharp**: Professional bettor or bookmaker
- **Steam Move**: Sudden line movement across multiple books
- **Vig/Juice**: Bookmaker commission
