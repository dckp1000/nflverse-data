/**
 * Fetch Odds Function
 *
 * Purpose: Fetch real-time odds from The Odds API and store in Appwrite database
 * Trigger: Scheduled (every 5 minutes)
 * Runtime: Node.js 18
 */

const sdk = require('node-appwrite');
const axios = require('axios');

module.exports = async ({ req, res, log, error }) => {
  try {
    log('Starting fetch_odds function...');

    // Initialize Appwrite Client
    const client = new sdk.Client()
      .setEndpoint(process.env.APPWRITE_ENDPOINT || 'https://cloud.appwrite.io/v1')
      .setProject(process.env.APPWRITE_PROJECT_ID)
      .setKey(process.env.APPWRITE_API_KEY);

    const databases = new sdk.Databases(client);
    const functions = new sdk.Functions(client);

    // The Odds API configuration
    const ODDS_API_KEY = process.env.ODDS_API_KEY;
    const SPORT = 'americanfootball_nfl';
    const REGIONS = 'us,us2'; // US bookmakers
    const MARKETS = 'h2h,spreads,totals'; // Moneylines, spreads, totals
    const ODDS_FORMAT = 'american'; // American odds format

    const oddsApiUrl = `https://api.the-odds-api.com/v4/sports/${SPORT}/odds/`;
    const params = {
      apiKey: ODDS_API_KEY,
      regions: REGIONS,
      markets: MARKETS,
      oddsFormat: ODDS_FORMAT,
      dateFormat: 'iso'
    };

    log(`Fetching odds from The Odds API for sport: ${SPORT}`);

    // Fetch odds from The Odds API
    const response = await axios.get(oddsApiUrl, { params });
    const games = response.data;

    log(`Fetched ${games.length} games from The Odds API`);
    log(`API requests remaining: ${response.headers['x-requests-remaining']}`);

    // Track stats
    let updatedCount = 0;
    let createdCount = 0;
    const triggerIds = [];

    // Process each game
    for (const game of games) {
      const gameId = game.id;
      const commenceTime = new Date(game.commence_time);

      log(`Processing game: ${game.away_team} @ ${game.home_team}`);

      // Process each bookmaker's odds
      for (const bookmaker of game.bookmakers) {
        const documentId = `${gameId}_${bookmaker.key}`;

        // Prepare odds data
        const oddsData = {
          game_id: gameId,
          sport: game.sport_key,
          commence_time: commenceTime.toISOString(),
          home_team: game.home_team,
          away_team: game.away_team,
          bookmaker: bookmaker.key,
          bookmaker_title: bookmaker.title,
          last_update: new Date(bookmaker.last_update).toISOString(),
          spreads: JSON.stringify(extractMarket(bookmaker.markets, 'spreads')),
          totals: JSON.stringify(extractMarket(bookmaker.markets, 'totals')),
          moneylines: JSON.stringify(extractMarket(bookmaker.markets, 'h2h'))
        };

        try {
          // Try to update existing document
          await databases.updateDocument(
            process.env.APPWRITE_DATABASE_ID,
            process.env.APPWRITE_ODDS_COLLECTION_ID,
            documentId,
            oddsData
          );
          updatedCount++;
        } catch (err) {
          // If document doesn't exist, create it
          if (err.code === 404) {
            await databases.createDocument(
              process.env.APPWRITE_DATABASE_ID,
              process.env.APPWRITE_ODDS_COLLECTION_ID,
              documentId,
              oddsData
            );
            createdCount++;
          } else {
            throw err;
          }
        }

        // Add to trigger list for calculate_ev
        triggerIds.push(documentId);
      }
    }

    log(`✅ Updated ${updatedCount} odds documents`);
    log(`✅ Created ${createdCount} new odds documents`);

    // Trigger calculate_ev function for updated odds
    if (triggerIds.length > 0) {
      log(`Triggering calculate_ev function for ${triggerIds.length} odds...`);

      // Trigger calculate_ev function
      await functions.createExecution(
        process.env.CALCULATE_EV_FUNCTION_ID,
        JSON.stringify({ trigger_ids: triggerIds }),
        false, // Not async
        '/',
        'POST'
      );

      log('✅ Triggered calculate_ev function');
    }

    return res.json({
      success: true,
      games_fetched: games.length,
      odds_updated: updatedCount,
      odds_created: createdCount,
      api_requests_remaining: response.headers['x-requests-remaining'],
      timestamp: new Date().toISOString()
    });

  } catch (err) {
    error(`Error in fetch_odds: ${err.message}`);
    error(err.stack);

    return res.json({
      success: false,
      error: err.message,
      timestamp: new Date().toISOString()
    }, 500);
  }
};

/**
 * Extract market data from bookmaker markets
 */
function extractMarket(markets, marketType) {
  const market = markets.find(m => m.key === marketType);
  if (!market) return null;

  const result = {
    last_update: market.last_update,
    outcomes: {}
  };

  for (const outcome of market.outcomes) {
    result.outcomes[outcome.name] = {
      price: outcome.price,
      point: outcome.point || null
    };
  }

  return result;
}
