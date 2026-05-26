/**
 * Calculate EV Function
 *
 * Purpose: Calculate +EV using RPE v4.0 algorithm
 * Trigger: When new odds are added/updated
 * Runtime: Node.js 18
 */

const sdk = require('node-appwrite');

module.exports = async ({ req, res, log, error }) => {
  try {
    log('Starting calculate_ev function...');

    // Initialize Appwrite Client
    const client = new sdk.Client()
      .setEndpoint(process.env.APPWRITE_ENDPOINT || 'https://cloud.appwrite.io/v1')
      .setProject(process.env.APPWRITE_PROJECT_ID)
      .setKey(process.env.APPWRITE_API_KEY);

    const databases = new sdk.Databases(client);
    const functions = new sdk.Functions(client);

    // Configuration
    const SHARP_BOOKS = (process.env.SHARP_BOOKS || 'pinnacle,bookmaker,circa').split(',');
    const SOFT_BOOKS = ['draftkings', 'fanduel', 'betmgm', 'caesars'];
    const DEVIG_METHOD = process.env.DEVIG_METHOD || 'multiplicative';
    const MIN_EV_THRESHOLD = parseFloat(process.env.MIN_EV_THRESHOLD || '3.0');

    // Get trigger data
    const payload = JSON.parse(req.body || '{}');
    const triggerIds = payload.trigger_ids || [];

    log(`Processing ${triggerIds.length} odds documents...`);

    // Get all odds for games that were updated
    const gameIds = [...new Set(triggerIds.map(id => id.split('_')[0]))];

    let evOpportunities = 0;
    const highEvBets = [];

    for (const gameId of gameIds) {
      log(`Analyzing game: ${gameId}`);

      // Get all odds for this game
      const oddsResponse = await databases.listDocuments(
        process.env.APPWRITE_DATABASE_ID,
        process.env.APPWRITE_ODDS_COLLECTION_ID,
        [
          sdk.Query.equal('game_id', gameId)
        ]
      );

      const allOdds = oddsResponse.documents;
      log(`Found ${allOdds.length} bookmaker odds for game ${gameId}`);

      // Separate sharp and soft book odds
      const sharpOdds = allOdds.filter(o => SHARP_BOOKS.includes(o.bookmaker));
      const softOdds = allOdds.filter(o => SOFT_BOOKS.includes(o.bookmaker));

      if (sharpOdds.length === 0) {
        log(`No sharp book odds found for game ${gameId}, skipping...`);
        continue;
      }

      log(`Sharp books: ${sharpOdds.length}, Soft books: ${softOdds.length}`);

      // Calculate true probabilities from sharp books
      const trueProbabilities = calculateTrueProbabilities(sharpOdds, DEVIG_METHOD);

      // Compare against soft books to find +EV
      for (const softBook of softOdds) {
        const spreads = JSON.parse(softBook.spreads || '{}');
        const totals = JSON.parse(softBook.totals || '{}');
        const moneylines = JSON.parse(softBook.moneylines || '{}');

        // Check spreads
        if (spreads.outcomes && trueProbabilities.spreads) {
          for (const [team, data] of Object.entries(spreads.outcomes)) {
            const trueProb = trueProbabilities.spreads[team];
            if (trueProb) {
              const ev = calculateEV(trueProb, data.price);
              if (ev >= MIN_EV_THRESHOLD) {
                highEvBets.push({
                  game_id: gameId,
                  home_team: softBook.home_team,
                  away_team: softBook.away_team,
                  bet_type: 'spread',
                  team: team,
                  line: data.point,
                  odds: data.price,
                  bookmaker: softBook.bookmaker,
                  true_probability: trueProb,
                  ev_percentage: ev,
                  commence_time: softBook.commence_time
                });
                evOpportunities++;
                log(`🔥 +EV found: ${team} ${data.point} @ ${data.price} (${ev.toFixed(2)}%)`);
              }
            }
          }
        }

        // Check totals
        if (totals.outcomes && trueProbabilities.totals) {
          for (const [outcome, data] of Object.entries(totals.outcomes)) {
            const trueProb = trueProbabilities.totals[outcome];
            if (trueProb) {
              const ev = calculateEV(trueProb, data.price);
              if (ev >= MIN_EV_THRESHOLD) {
                highEvBets.push({
                  game_id: gameId,
                  home_team: softBook.home_team,
                  away_team: softBook.away_team,
                  bet_type: 'total',
                  outcome: outcome,
                  line: data.point,
                  odds: data.price,
                  bookmaker: softBook.bookmaker,
                  true_probability: trueProb,
                  ev_percentage: ev,
                  commence_time: softBook.commence_time
                });
                evOpportunities++;
                log(`🔥 +EV found: ${outcome} ${data.point} @ ${data.price} (${ev.toFixed(2)}%)`);
              }
            }
          }
        }

        // Check moneylines
        if (moneylines.outcomes && trueProbabilities.moneylines) {
          for (const [team, data] of Object.entries(moneylines.outcomes)) {
            const trueProb = trueProbabilities.moneylines[team];
            if (trueProb) {
              const ev = calculateEV(trueProb, data.price);
              if (ev >= MIN_EV_THRESHOLD) {
                highEvBets.push({
                  game_id: gameId,
                  home_team: softBook.home_team,
                  away_team: softBook.away_team,
                  bet_type: 'moneyline',
                  team: team,
                  odds: data.price,
                  bookmaker: softBook.bookmaker,
                  true_probability: trueProb,
                  ev_percentage: ev,
                  commence_time: softBook.commence_time
                });
                evOpportunities++;
                log(`🔥 +EV found: ${team} ML @ ${data.price} (${ev.toFixed(2)}%)`);
              }
            }
          }
        }
      }
    }

    log(`✅ Found ${evOpportunities} +EV opportunities`);

    // Trigger alert generation if high +EV found
    if (highEvBets.length > 0) {
      log(`Triggering generate_alerts function for ${highEvBets.length} bets...`);

      await functions.createExecution(
        process.env.GENERATE_ALERTS_FUNCTION_ID,
        JSON.stringify({ high_ev_bets: highEvBets }),
        false,
        '/',
        'POST'
      );

      log('✅ Triggered generate_alerts function');
    }

    return res.json({
      success: true,
      games_analyzed: gameIds.length,
      ev_opportunities: evOpportunities,
      high_ev_bets: highEvBets.length,
      timestamp: new Date().toISOString()
    });

  } catch (err) {
    error(`Error in calculate_ev: ${err.message}`);
    error(err.stack);

    return res.json({
      success: false,
      error: err.message,
      timestamp: new Date().toISOString()
    }, 500);
  }
};

/**
 * Calculate true probabilities from sharp books using devig
 */
function calculateTrueProbabilities(sharpOdds, method) {
  const result = {
    spreads: {},
    totals: {},
    moneylines: {}
  };

  // Average sharp book odds (simple approach - can be improved)
  const avgOdds = {
    spreads: {},
    totals: {},
    moneylines: {}
  };

  for (const odds of sharpOdds) {
    const spreads = JSON.parse(odds.spreads || '{}');
    const totals = JSON.parse(odds.totals || '{}');
    const moneylines = JSON.parse(odds.moneylines || '{}');

    // Aggregate spreads
    if (spreads.outcomes) {
      for (const [team, data] of Object.entries(spreads.outcomes)) {
        if (!avgOdds.spreads[team]) avgOdds.spreads[team] = [];
        avgOdds.spreads[team].push(data.price);
      }
    }

    // Aggregate totals
    if (totals.outcomes) {
      for (const [outcome, data] of Object.entries(totals.outcomes)) {
        if (!avgOdds.totals[outcome]) avgOdds.totals[outcome] = [];
        avgOdds.totals[outcome].push(data.price);
      }
    }

    // Aggregate moneylines
    if (moneylines.outcomes) {
      for (const [team, data] of Object.entries(moneylines.outcomes)) {
        if (!avgOdds.moneylines[team]) avgOdds.moneylines[team] = [];
        avgOdds.moneylines[team].push(data.price);
      }
    }
  }

  // Calculate true probabilities for each market
  for (const [team, prices] of Object.entries(avgOdds.spreads)) {
    const avgPrice = prices.reduce((a, b) => a + b, 0) / prices.length;
    result.spreads[team] = devigOdds(avgPrice, method);
  }

  for (const [outcome, prices] of Object.entries(avgOdds.totals)) {
    const avgPrice = prices.reduce((a, b) => a + b, 0) / prices.length;
    result.totals[outcome] = devigOdds(avgPrice, method);
  }

  for (const [team, prices] of Object.entries(avgOdds.moneylines)) {
    const avgPrice = prices.reduce((a, b) => a + b, 0) / prices.length;
    result.moneylines[team] = devigOdds(avgPrice, method);
  }

  return result;
}

/**
 * Devig American odds to true probability
 */
function devigOdds(americanOdds, method = 'multiplicative') {
  // Convert American odds to implied probability
  let impliedProb;
  if (americanOdds > 0) {
    impliedProb = 100 / (americanOdds + 100);
  } else {
    impliedProb = Math.abs(americanOdds) / (Math.abs(americanOdds) + 100);
  }

  // Simple devig: assume 50/50 market with symmetric vig
  // For proper devig, need both sides of market
  // This is simplified for demonstration
  const vigFactor = 0.95; // Assume 5% vig
  return impliedProb * vigFactor;
}

/**
 * Calculate +EV percentage
 */
function calculateEV(trueProb, americanOdds) {
  // Convert American odds to decimal
  let decimalOdds;
  if (americanOdds > 0) {
    decimalOdds = (americanOdds / 100) + 1;
  } else {
    decimalOdds = (100 / Math.abs(americanOdds)) + 1;
  }

  // Calculate EV
  const profit = decimalOdds - 1;
  const ev = (trueProb * profit) - ((1 - trueProb) * 1);
  const evPercentage = ev * 100;

  return evPercentage;
}
