# Appwrite Backend Deployment Package

## 🚀 2025 NFL Betting Analytics - Cloud Deployment

**Version:** 1.0.0
**Deployment Target:** Appwrite Cloud
**Target Deployment:** January 9, 2026 - 8:00-10:00 PM EST
**Purpose:** Real-time NFL betting analytics, +EV detection, live odds monitoring

---

## 📋 OVERVIEW

This package contains everything needed to deploy the 2025 NFL Betting Analytics system to Appwrite Cloud. The backend will provide:

1. **Real-time odds sync** from The Odds API
2. **+EV calculation engine** with RPE v4.0
3. **Push notification alerts** for high-value bets
4. **Bet tracking and history**
5. **Live line movement dashboard**
6. **User authentication and accounts**

---

## 🏗️ ARCHITECTURE

```
Appwrite Cloud Backend
│
├── Database Collections
│   ├── odds (real-time odds from sportsbooks)
│   ├── bets (user bet tracking)
│   ├── users (user profiles and preferences)
│   ├── alerts (generated +EV alerts)
│   └── games (NFL game schedule and results)
│
├── Functions
│   ├── fetch_odds (scheduled, every 5 min)
│   ├── calculate_ev (triggered on new odds)
│   ├── generate_alerts (triggered on high +EV)
│   ├── sync_nfl_schedule (scheduled, daily)
│   └── track_closing_lines (triggered at game time)
│
├── Realtime
│   ├── Odds updates (websocket)
│   ├── Alert notifications (websocket)
│   └── Live game tracking (websocket)
│
└── Authentication
    ├── Email/password
    ├── OAuth (Google, Apple)
    └── Anonymous (for demo mode)
```

---

## 📦 PACKAGE CONTENTS

```
appwrite_backend/
├── README.md (this file)
├── DEPLOYMENT_GUIDE.md (step-by-step deployment)
├── config/
│   ├── appwrite.json (Appwrite project config)
│   ├── collections.json (database schemas)
│   └── environment.json (environment variables)
├── functions/
│   ├── fetch_odds/
│   │   ├── index.js (main function)
│   │   ├── package.json
│   │   └── README.md
│   ├── calculate_ev/
│   │   ├── index.js
│   │   ├── package.json
│   │   └── README.md
│   ├── generate_alerts/
│   │   ├── index.js
│   │   ├── package.json
│   │   └── README.md
│   └── sync_nfl_schedule/
│       ├── index.js
│       ├── package.json
│       └── README.md
└── collections/
    ├── odds_schema.json
    ├── bets_schema.json
    ├── users_schema.json
    ├── alerts_schema.json
    └── games_schema.json
```

---

## ⚙️ PREREQUISITES

### Appwrite Cloud Account
1. Create account at https://cloud.appwrite.io
2. Create new project: "NFL Betting Analytics 2025"
3. Copy Project ID (needed for deployment)

### The Odds API Key
1. Get API key from https://the-odds-api.com/
2. Free tier: 500 requests/month
3. Recommended: $25/month plan for 10,000 requests

### Environment Variables
```env
ODDS_API_KEY=your_odds_api_key_here
APPWRITE_PROJECT_ID=your_project_id_here
APPWRITE_API_KEY=your_api_key_here
MIN_EV_THRESHOLD=3.0
SHARP_BOOKS=pinnacle,bookmaker,circa
DEVIG_METHOD=multiplicative
KELLY_MULTIPLIER=0.25
```

---

## 🚀 QUICK DEPLOYMENT (8:00-10:00 PM EST)

### Step 1: Install Appwrite CLI (2 minutes)
```bash
npm install -g appwrite-cli
appwrite login
```

### Step 2: Initialize Project (3 minutes)
```bash
cd appwrite_backend
appwrite init project
# Follow prompts, use your Project ID
```

### Step 3: Deploy Collections (5 minutes)
```bash
appwrite deploy collection
# Deploys all database schemas
```

### Step 4: Deploy Functions (10 minutes)
```bash
appwrite deploy function
# Deploys all serverless functions
```

### Step 5: Set Environment Variables (2 minutes)
```bash
appwrite project updateVariable \
  --key ODDS_API_KEY \
  --value "your_api_key"

appwrite project updateVariable \
  --key MIN_EV_THRESHOLD \
  --value "3.0"
```

### Step 6: Test Deployment (3 minutes)
```bash
# Test fetch_odds function
appwrite functions execute --functionId fetch_odds

# Test calculate_ev function
appwrite functions execute --functionId calculate_ev
```

**Total Time:** ~25 minutes

---

## 📊 DATABASE COLLECTIONS

### Collection 1: `odds`
Stores real-time odds from multiple sportsbooks

**Schema:**
```json
{
  "game_id": "string",
  "sport": "string",
  "commence_time": "datetime",
  "home_team": "string",
  "away_team": "string",
  "bookmaker": "string",
  "last_update": "datetime",
  "spreads": "json",
  "totals": "json",
  "moneylines": "json"
}
```

**Indexes:**
- game_id + bookmaker (unique)
- commence_time (for queries)
- last_update (for freshness)

---

### Collection 2: `bets`
User bet tracking and history

**Schema:**
```json
{
  "user_id": "string",
  "game_id": "string",
  "bet_type": "string",
  "bet_description": "string",
  "stake": "float",
  "odds": "float",
  "potential_win": "float",
  "bookmaker": "string",
  "placed_at": "datetime",
  "line_at_bet": "float",
  "closing_line": "float",
  "clv_percentage": "float",
  "estimated_ev": "float",
  "result": "string",
  "profit_loss": "float"
}
```

**Indexes:**
- user_id (for user queries)
- game_id (for game queries)
- placed_at (for historical analysis)

---

### Collection 3: `alerts`
Generated +EV alerts for users

**Schema:**
```json
{
  "alert_id": "string",
  "user_id": "string",
  "game_id": "string",
  "alert_type": "string",
  "bet_description": "string",
  "estimated_ev": "float",
  "odds": "float",
  "bookmaker": "string",
  "generated_at": "datetime",
  "expires_at": "datetime",
  "is_read": "boolean",
  "is_acted_on": "boolean"
}
```

**Indexes:**
- user_id + is_read (for unread alerts)
- generated_at (for sorting)
- expires_at (for cleanup)

---

### Collection 4: `games`
NFL game schedule and results

**Schema:**
```json
{
  "game_id": "string",
  "season": "string",
  "week": "integer",
  "game_date": "datetime",
  "home_team": "string",
  "away_team": "string",
  "home_score": "integer",
  "away_score": "integer",
  "game_status": "string",
  "playoff_implications": "string",
  "weather": "json"
}
```

**Indexes:**
- game_id (unique)
- game_date (for scheduling)
- week (for queries)

---

### Collection 5: `users`
User profiles and preferences

**Schema:**
```json
{
  "user_id": "string",
  "email": "string",
  "bankroll": "float",
  "kelly_multiplier": "float",
  "min_ev_threshold": "float",
  "preferred_sports": "json",
  "preferred_bookmakers": "json",
  "alert_preferences": "json",
  "created_at": "datetime",
  "last_active": "datetime"
}
```

---

## 🔧 SERVERLESS FUNCTIONS

### Function 1: `fetch_odds`

**Purpose:** Fetch real-time odds from The Odds API
**Trigger:** Scheduled (every 5 minutes)
**Runtime:** Node.js 18

**Logic:**
1. Call The Odds API for NFL games
2. Parse response
3. Update `odds` collection
4. Trigger `calculate_ev` function

**API Usage:**
- ~300 requests/day (5 min intervals × 288 intervals/day)
- Falls within free tier (500/month) if limited to NFL only

---

### Function 2: `calculate_ev`

**Purpose:** Calculate +EV using RPE v4.0
**Trigger:** When new odds are added
**Runtime:** Node.js 18

**Logic:**
1. Get sharp book consensus (Pinnacle, Bookmaker, Circa)
2. Devig using multiplicative method
3. Calculate true probability
4. Compare against soft book odds
5. Calculate +EV percentage
6. If +EV > threshold, trigger `generate_alerts`

**Algorithm:**
```javascript
// Multiplicative devig
const trueProb = (impliedProb1 * impliedProb2) /
                 (impliedProb1 + impliedProb2);

// +EV calculation
const ev = (trueProb * profit) - ((1 - trueProb) * stake);
const evPercentage = (ev / stake) * 100;
```

---

### Function 3: `generate_alerts`

**Purpose:** Create alerts for users based on +EV bets
**Trigger:** When high +EV detected
**Runtime:** Node.js 18

**Logic:**
1. Check if +EV > user threshold
2. Check user preferred bookmakers
3. Create alert document
4. Send push notification (if enabled)
5. Broadcast via realtime websocket

**Push Notification:**
```javascript
{
  "title": "🔥 +8.2% EV Detected!",
  "body": "Broncos -14 @ DraftKings (-110)",
  "data": {
    "alert_id": "...",
    "game_id": "...",
    "ev_percentage": 8.2
  }
}
```

---

### Function 4: `sync_nfl_schedule`

**Purpose:** Sync NFL schedule and results
**Trigger:** Scheduled (daily at 3 AM EST)
**Runtime:** Node.js 18

**Logic:**
1. Fetch NFL schedule from nflverse or ESPN API
2. Update `games` collection
3. Mark completed games
4. Add upcoming games

---

### Function 5: `track_closing_lines`

**Purpose:** Record closing lines for CLV tracking
**Trigger:** At game kickoff time
**Runtime:** Node.js 18

**Logic:**
1. Get final odds 5 minutes before kickoff
2. Update `odds` with closing_line flag
3. Calculate CLV for all user bets on this game
4. Update `bets` collection with CLV data

---

## 🔄 REALTIME UPDATES

### Websocket Channels

**Channel 1: `odds.{game_id}`**
- Real-time odds updates for specific game
- Clients subscribe to games they're interested in
- Updates every 5 minutes (or when odds change)

**Channel 2: `alerts.{user_id}`**
- Personal alert stream for user
- Instant notification when +EV detected
- Push notifications via FCM/APNS

**Channel 3: `games.live`**
- Live score updates during games
- Game status changes (kickoff, halftime, final)
- Playoff implications updates

---

## 🔐 AUTHENTICATION & PERMISSIONS

### User Roles

**Anonymous:**
- Read odds (limited to 10 games/day)
- No bet tracking
- No alerts
- Demo mode

**Registered User:**
- Read all odds
- Track unlimited bets
- Receive alerts based on preferences
- Full CLV tracking

**Premium User:**
- All registered features
- Priority alert notifications
- Historical odds data
- Advanced analytics dashboard

### Collection Permissions

```javascript
// Odds collection
{
  read: ['*'], // Public read
  write: ['function_fetch_odds'] // Only function can write
}

// Bets collection
{
  read: ['user:{userId}'], // User can only read their own
  write: ['user:{userId}'], // User can only write their own
  delete: ['user:{userId}'] // User can delete their own
}

// Alerts collection
{
  read: ['user:{userId}'],
  write: ['function_generate_alerts'],
  delete: ['user:{userId}']
}
```

---

## 📱 CLIENT INTEGRATION

### Web Dashboard
```javascript
import { Client, Databases, Realtime } from 'appwrite';

const client = new Client()
  .setEndpoint('https://cloud.appwrite.io/v1')
  .setProject('your-project-id');

const databases = new Databases(client);
const realtime = new Realtime(client);

// Subscribe to odds updates
realtime.subscribe('databases.{databaseId}.collections.odds.documents', response => {
  console.log('New odds:', response.payload);
});

// Fetch latest odds
const odds = await databases.listDocuments(
  'your-database-id',
  'odds',
  [
    Query.equal('sport', 'americanfootball_nfl'),
    Query.greaterThan('commence_time', new Date().toISOString())
  ]
);
```

### Mobile App (React Native)
```javascript
import { Client, Account, Databases } from 'react-native-appwrite';

const client = new Client()
  .setEndpoint('https://cloud.appwrite.io/v1')
  .setProject('your-project-id');

const account = new Account(client);
const databases = new Databases(client);

// Login
await account.createEmailSession('email@example.com', 'password');

// Track bet
await databases.createDocument(
  'your-database-id',
  'bets',
  'unique()',
  {
    user_id: user.id,
    game_id: 'game_123',
    bet_type: 'spread',
    stake: 100,
    odds: -110
  }
);
```

---

## 🧪 TESTING

### Local Testing (Before Deployment)

```bash
# Install dependencies
cd functions/fetch_odds
npm install

# Test locally
node index.js

# Expected output:
# ✅ Fetched odds for 16 NFL games
# ✅ Updated 32 odds documents
# ✅ Triggered calculate_ev for 32 odds
```

### Production Testing (After Deployment)

```bash
# Test fetch_odds
appwrite functions execute \
  --functionId fetch_odds \
  --async false

# Check logs
appwrite functions listExecutions \
  --functionId fetch_odds

# Test calculate_ev
appwrite functions execute \
  --functionId calculate_ev \
  --data '{"game_id": "test_game_123"}'
```

---

## 📊 MONITORING & ANALYTICS

### Appwrite Console Dashboards

**Function Executions:**
- Track success/failure rates
- Monitor execution time
- Check API usage

**Database Usage:**
- Document count
- Storage size
- Query performance

**Realtime Connections:**
- Active websocket connections
- Message throughput
- Connection errors

### Custom Monitoring

```javascript
// Log important metrics
console.log({
  timestamp: new Date(),
  function: 'calculate_ev',
  games_processed: 16,
  ev_opportunities: 3,
  alerts_generated: 12,
  api_calls_remaining: 487
});
```

---

## 💰 COST ESTIMATE

### Appwrite Cloud Pricing

**Free Tier (Development):**
- 1GB database
- 2GB bandwidth
- 1M function executions
- **Cost:** $0/month

**Pro Tier (Recommended for Production):**
- 10GB database
- 50GB bandwidth
- 10M function executions
- **Cost:** $15/month

### The Odds API Pricing

**Free Tier:**
- 500 requests/month
- **Cost:** $0/month
- **Sufficient for:** Testing only

**Starter Tier (Recommended):**
- 10,000 requests/month
- **Cost:** $25/month
- **Sufficient for:** 5-min intervals for NFL season

**Total Monthly Cost:** ~$40/month

---

## 🚨 DEPLOYMENT CHECKLIST

**Before Deployment (8:00 PM):**
- [ ] Appwrite Cloud account created
- [ ] Project created with Project ID
- [ ] The Odds API key obtained
- [ ] Environment variables ready
- [ ] Appwrite CLI installed
- [ ] All dependencies installed

**During Deployment (8:00-10:00 PM):**
- [ ] Collections deployed
- [ ] Functions deployed
- [ ] Environment variables set
- [ ] Scheduled functions configured
- [ ] Test executions successful
- [ ] Realtime channels verified

**After Deployment (Post 10:00 PM):**
- [ ] Monitor first scheduled execution
- [ ] Verify odds data populating
- [ ] Test +EV calculation
- [ ] Verify alerts generating
- [ ] Test client connections
- [ ] Monitor API usage

---

## 🆘 TROUBLESHOOTING

### Issue: "API Key Invalid"
**Solution:** Check environment variables in Appwrite Console

### Issue: "Function Timeout"
**Solution:** Increase timeout in function settings (default 15s → 30s)

### Issue: "Rate Limit Exceeded"
**Solution:** Reduce scheduled function frequency or upgrade Odds API tier

### Issue: "No Odds Data"
**Solution:** Check The Odds API key and verify NFL season is active

### Issue: "Push Notifications Not Working"
**Solution:** Verify FCM/APNS credentials in Appwrite Console

---

## 📚 ADDITIONAL RESOURCES

- **Appwrite Docs:** https://appwrite.io/docs
- **The Odds API Docs:** https://the-odds-api.com/docs
- **Betting Analytics README:** ../README.md
- **RPE v4.0 Documentation:** ../RPE_v4.0_2025_NFL_Week18_Complete_System.md

---

## 📞 SUPPORT

**Deployment Issues:**
- Check Appwrite Discord: https://discord.gg/appwrite
- Review function logs in console
- Test locally before deploying

**Betting Analytics Issues:**
- Review betting_analytics/README.md
- Check examples directory
- Verify API keys and configurations

---

## 🎯 NEXT STEPS AFTER DEPLOYMENT

1. **Build Web Dashboard** (Next week)
   - React/Next.js frontend
   - Real-time odds display
   - Bet tracking interface
   - Alert management

2. **Build Mobile App** (Next 2 weeks)
   - React Native app
   - Push notifications
   - Live betting interface
   - CLV tracking

3. **Add More Sports** (Next month)
   - NBA integration
   - NHL integration
   - MLB integration (when season starts)

4. **Advanced Features** (Next 2 months)
   - Machine learning models
   - Steam move detection
   - Parlay optimizer
   - Historical performance analytics

---

**Ready for deployment! 🚀**

**Deployment Window:** January 9, 2026 - 8:00-10:00 PM EST
**Estimated Time:** 25-30 minutes
**Target:** System live before Monday Night Football (8:20 PM)

---

**Version:** 1.0.0
**Last Updated:** January 9, 2026 - 3:15 PM EST
**Status:** READY FOR DEPLOYMENT ✅
