# Appwrite Backend - Step-by-Step Deployment Guide

**Target Deployment:** January 9, 2026 - 8:00-10:00 PM EST
**Estimated Time:** 25-30 minutes
**Goal:** System live before Monday Night Football (8:20 PM)

---

## 🎯 PRE-DEPLOYMENT CHECKLIST

Before starting deployment, ensure you have:

- [ ] Appwrite Cloud account (https://cloud.appwrite.io)
- [ ] The Odds API key (https://the-odds-api.com/)
- [ ] Node.js 18+ installed
- [ ] Git installed
- [ ] Text editor (VS Code, etc.)
- [ ] 25-30 minutes of uninterrupted time

---

## 📝 STEP-BY-STEP DEPLOYMENT

### STEP 1: Create Appwrite Project (3 minutes)

1. **Go to Appwrite Console**
   - Visit: https://cloud.appwrite.io
   - Log in (or create account if needed)

2. **Create New Project**
   - Click "Create Project"
   - Name: "NFL Betting Analytics 2025"
   - Region: Choose closest to you (US East recommended)
   - Click "Create"

3. **Copy Project ID**
   - You'll see Project ID at top of dashboard
   - Copy it - you'll need it multiple times
   - Example: `65a1b2c3d4e5f6g7h8i9`

4. **Generate API Key**
   - Go to "Settings" → "API Keys"
   - Click "Create API Key"
   - Name: "Backend Functions"
   - Scopes: Select ALL (or at minimum: databases.read, databases.write, functions.execute)
   - Click "Create"
   - **IMPORTANT:** Copy the API key NOW - you can't see it again!

---

### STEP 2: Install Appwrite CLI (2 minutes)

```bash
# Install globally
npm install -g appwrite-cli

# Verify installation
appwrite --version

# Login to Appwrite
appwrite login

# Follow prompts:
# - Enter your Appwrite Cloud email
# - Enter your password
# - You'll see "✓ Success"
```

---

### STEP 3: Initialize Project (2 minutes)

```bash
# Navigate to appwrite_backend directory
cd betting_analytics/appwrite_backend

# Initialize Appwrite project
appwrite init project

# Follow prompts:
# - Project ID: [paste your Project ID from Step 1]
# - Project name: NFL Betting Analytics 2025
# - Configuration file: appwrite.json (default)

# You should see: "✓ Success Project initialized"
```

---

### STEP 4: Create Database (2 minutes)

```bash
# Create database
appwrite databases create \
  --databaseId "nfl_betting_db" \
  --name "NFL Betting Database"

# You should see:
# ✓ Success Database created
# Database ID: nfl_betting_db
```

**Save this Database ID** - you'll need it for collections

---

### STEP 5: Create Collections (8 minutes)

#### Collection 1: Odds

```bash
appwrite databases createCollection \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --name "Odds" \
  --permissions 'read("any")' \
  --documentSecurity true

# Add attributes
appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "game_id" \
  --size 100 \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "sport" \
  --size 50 \
  --required true

appwrite databases createDatetimeAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "commence_time" \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "home_team" \
  --size 100 \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "away_team" \
  --size 100 \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "bookmaker" \
  --size 50 \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "bookmaker_title" \
  --size 100 \
  --required true

appwrite databases createDatetimeAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "last_update" \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "spreads" \
  --size 10000 \
  --required false

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "totals" \
  --size 10000 \
  --required false

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "moneylines" \
  --size 10000 \
  --required false

# Create indexes
appwrite databases createIndex \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "game_bookmaker" \
  --type "key" \
  --attributes "game_id" "bookmaker"

appwrite databases createIndex \
  --databaseId "nfl_betting_db" \
  --collectionId "odds" \
  --key "commence_time_idx" \
  --type "key" \
  --attributes "commence_time"
```

#### Collection 2: Alerts (Simplified for time)

```bash
appwrite databases createCollection \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --name "Alerts" \
  --documentSecurity true

# Add key attributes (you can add more later)
appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --key "user_id" \
  --size 100 \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --key "game_id" \
  --size 100 \
  --required true

appwrite databases createStringAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --key "bet_description" \
  --size 500 \
  --required true

appwrite databases createFloatAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --key "estimated_ev" \
  --required true

appwrite databases createDatetimeAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --key "generated_at" \
  --required true

appwrite databases createBooleanAttribute \
  --databaseId "nfl_betting_db" \
  --collectionId "alerts" \
  --key "is_read" \
  --required true \
  --default false
```

**Note:** For collections `bets`, `users`, and `games`, you can create them later. Focus on `odds` and `alerts` for tonight's deployment.

---

### STEP 6: Deploy Functions (5 minutes)

#### Deploy fetch_odds function

```bash
# Navigate to function directory
cd functions/fetch_odds

# Install dependencies
npm install

# Go back to root
cd ../..

# Deploy function
appwrite functions create \
  --functionId "fetch_odds" \
  --name "Fetch Odds" \
  --runtime "node-18.0" \
  --execute "users" \
  --events "" \
  --schedule "*/5 * * * *" \
  --timeout 30

# Deploy code
appwrite functions createDeployment \
  --functionId "fetch_odds" \
  --activate true \
  --entrypoint "functions/fetch_odds/index.js" \
  --code "."
```

#### Deploy calculate_ev function

```bash
# Navigate to function directory
cd functions/calculate_ev

# Install dependencies
npm install

# Go back to root
cd ../..

# Deploy function
appwrite functions create \
  --functionId "calculate_ev" \
  --name "Calculate EV" \
  --runtime "node-18.0" \
  --execute "users" \
  --timeout 30

# Deploy code
appwrite functions createDeployment \
  --functionId "calculate_ev" \
  --activate true \
  --entrypoint "functions/calculate_ev/index.js" \
  --code "."
```

#### Deploy generate_alerts function

```bash
# Similar process for generate_alerts
appwrite functions create \
  --functionId "generate_alerts" \
  --name "Generate Alerts" \
  --runtime "node-18.0" \
  --execute "users" \
  --timeout 30

appwrite functions createDeployment \
  --functionId "generate_alerts" \
  --activate true \
  --entrypoint "functions/generate_alerts/index.js" \
  --code "."
```

---

### STEP 7: Set Environment Variables (3 minutes)

```bash
# Set environment variables for fetch_odds function
appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "ODDS_API_KEY" \
  --value "YOUR_ODDS_API_KEY_HERE"

appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "APPWRITE_DATABASE_ID" \
  --value "nfl_betting_db"

appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "APPWRITE_ODDS_COLLECTION_ID" \
  --value "odds"

appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "APPWRITE_PROJECT_ID" \
  --value "YOUR_PROJECT_ID_HERE"

appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "APPWRITE_API_KEY" \
  --value "YOUR_API_KEY_HERE"

appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "CALCULATE_EV_FUNCTION_ID" \
  --value "calculate_ev"

# Repeat for calculate_ev and generate_alerts functions
# (Similar variables, adjust as needed)
```

---

### STEP 8: Test Deployment (3 minutes)

```bash
# Test fetch_odds function
appwrite functions execute \
  --functionId "fetch_odds" \
  --async false

# Check output - you should see:
# ✓ Success
# {
#   "success": true,
#   "games_fetched": 3,
#   "odds_updated": 0,
#   "odds_created": 48
# }

# View function logs
appwrite functions listExecutions \
  --functionId "fetch_odds" \
  --limit 5

# Test calculate_ev function
appwrite functions execute \
  --functionId "calculate_ev" \
  --async false
```

---

### STEP 9: Verify Data in Console (2 minutes)

1. **Go to Appwrite Console**
   - Navigate to Databases → nfl_betting_db → odds
   - You should see documents with odds data
   - Check a few documents to verify data looks correct

2. **Check Function Logs**
   - Navigate to Functions → fetch_odds → Executions
   - Look for successful executions
   - Check logs for any errors

---

### STEP 10: Enable Scheduled Execution (1 minute)

```bash
# Verify schedule is enabled for fetch_odds
# (Should already be set in Step 6, but verify)

# You can manually trigger it to test
appwrite functions execute --functionId "fetch_odds"
```

---

## ✅ POST-DEPLOYMENT VERIFICATION

### Check 1: Odds Data
```bash
# Query odds collection
appwrite databases listDocuments \
  --databaseId "nfl_betting_db" \
  --collectionId "odds"

# Should see: Multiple documents with odds data
```

### Check 2: Function Execution
```bash
# Check last 5 executions of fetch_odds
appwrite functions listExecutions \
  --functionId "fetch_odds" \
  --limit 5

# Should see: Recent successful executions
```

### Check 3: API Usage
- Check The Odds API dashboard
- Verify requests are being made
- Check remaining requests

---

## 🚨 TROUBLESHOOTING

### Issue: "Invalid API Key"
**Solution:**
```bash
# Re-set API key
appwrite functions updateVariable \
  --functionId "fetch_odds" \
  --key "ODDS_API_KEY" \
  --value "YOUR_CORRECT_API_KEY"
```

### Issue: "Function Timeout"
**Solution:**
```bash
# Increase timeout
appwrite functions update \
  --functionId "fetch_odds" \
  --timeout 60
```

### Issue: "No Odds Data"
**Solution:**
- Check The Odds API key is valid
- Verify NFL games are scheduled (season active)
- Check function logs for errors

---

## 📊 MONITORING

### Set Up Alerts
1. Go to Appwrite Console → Settings → Webhooks
2. Create webhook for function failures
3. Add your email/Slack/Discord webhook URL

### Monitor API Usage
- The Odds API Dashboard: Check remaining requests
- Appwrite Console: Monitor function executions

---

## 🎯 NEXT STEPS

After deployment is complete and verified:

1. **Monitor for 30 minutes**
   - Watch function executions
   - Verify odds data updating every 5 minutes
   - Check for any errors

2. **Test Manually**
   - Trigger functions manually to verify
   - Check database for expected data

3. **Optimize**
   - Adjust schedule if needed (5 min may be too frequent for free tier)
   - Add more collections (bets, users, games)
   - Deploy additional functions

4. **Build Frontend**
   - Web dashboard to view odds
   - Mobile app for alerts
   - Bet tracking interface

---

## 📞 SUPPORT

**Appwrite Issues:**
- Discord: https://discord.gg/appwrite
- Docs: https://appwrite.io/docs

**The Odds API Issues:**
- Docs: https://the-odds-api.com/docs
- Support: Contact via website

**Betting Analytics Issues:**
- Check ../README.md
- Review function logs in console

---

## ✅ DEPLOYMENT COMPLETE!

**Time to complete:** ~25-30 minutes
**Status:** System is live and updating odds every 5 minutes
**Next deployment window:** After testing (tomorrow)

**Congratulations! Your NFL Betting Analytics backend is now live! 🚀**

---

**Last Updated:** January 9, 2026 - 3:15 PM EST
**Status:** READY FOR DEPLOYMENT ✅
