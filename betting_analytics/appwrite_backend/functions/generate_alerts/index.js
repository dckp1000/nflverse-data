/**
 * Generate Alerts Function
 *
 * Purpose: Create alerts for users based on +EV bets
 * Trigger: When high +EV is detected
 * Runtime: Node.js 18
 */

const sdk = require('node-appwrite');

module.exports = async ({ req, res, log, error }) => {
  try {
    log('Starting generate_alerts function...');

    // Initialize Appwrite Client
    const client = new sdk.Client()
      .setEndpoint(process.env.APPWRITE_ENDPOINT || 'https://cloud.appwrite.io/v1')
      .setProject(process.env.APPWRITE_PROJECT_ID)
      .setKey(process.env.APPWRITE_API_KEY);

    const databases = new sdk.Databases(client);

    // Get high +EV bets from trigger
    const payload = JSON.parse(req.body || '{}');
    const highEvBets = payload.high_ev_bets || [];

    log(`Generating alerts for ${highEvBets.length} +EV bets...`);

    // Get all users with alert preferences
    const usersResponse = await databases.listDocuments(
      process.env.APPWRITE_DATABASE_ID,
      process.env.APPWRITE_USERS_COLLECTION_ID
    );

    const users = usersResponse.documents;
    log(`Found ${users.length} users`);

    let alertsCreated = 0;

    for (const bet of highEvBets) {
      log(`Processing bet: ${bet.bet_type} on ${bet.away_team} @ ${bet.home_team} (${bet.ev_percentage.toFixed(2)}% EV)`);

      // Create alerts for matching users
      for (const user of users) {
        // Check if user wants this type of alert
        const alertPrefs = JSON.parse(user.alert_preferences || '{}');
        const userEvThreshold = user.min_ev_threshold || 3.0;

        // Skip if bet EV is below user threshold
        if (bet.ev_percentage < userEvThreshold) {
          continue;
        }

        // Check preferred bookmakers
        const preferredBooks = JSON.parse(user.preferred_bookmakers || '[]');
        if (preferredBooks.length > 0 && !preferredBooks.includes(bet.bookmaker)) {
          continue;
        }

        // Check preferred sports
        const preferredSports = JSON.parse(user.preferred_sports || '[]');
        if (preferredSports.length > 0 && !preferredSports.includes('americanfootball_nfl')) {
          continue;
        }

        // Format bet description
        let betDescription;
        if (bet.bet_type === 'spread') {
          betDescription = `${bet.team} ${bet.line}`;
        } else if (bet.bet_type === 'total') {
          betDescription = `${bet.outcome} ${bet.line}`;
        } else {
          betDescription = `${bet.team} ML`;
        }

        // Create alert
        try {
          const alertData = {
            user_id: user.$id,
            game_id: bet.game_id,
            alert_type: 'high_ev',
            bet_type: bet.bet_type,
            bet_description: betDescription,
            game_description: `${bet.away_team} @ ${bet.home_team}`,
            estimated_ev: bet.ev_percentage,
            odds: bet.odds,
            bookmaker: bet.bookmaker,
            true_probability: bet.true_probability,
            commence_time: bet.commence_time,
            generated_at: new Date().toISOString(),
            expires_at: new Date(bet.commence_time).toISOString(), // Expires at game time
            is_read: false,
            is_acted_on: false
          };

          await databases.createDocument(
            process.env.APPWRITE_DATABASE_ID,
            process.env.APPWRITE_ALERTS_COLLECTION_ID,
            sdk.ID.unique(),
            alertData
          );

          alertsCreated++;
          log(`✅ Created alert for user ${user.$id}: ${betDescription} (${bet.ev_percentage.toFixed(2)}% EV)`);

          // Send push notification (if enabled)
          if (alertPrefs.push_notifications) {
            await sendPushNotification(user, bet, betDescription);
          }

        } catch (err) {
          error(`Failed to create alert for user ${user.$id}: ${err.message}`);
        }
      }
    }

    log(`✅ Created ${alertsCreated} alerts`);

    return res.json({
      success: true,
      bets_processed: highEvBets.length,
      alerts_created: alertsCreated,
      timestamp: new Date().toISOString()
    });

  } catch (err) {
    error(`Error in generate_alerts: ${err.message}`);
    error(err.stack);

    return res.json({
      success: false,
      error: err.message,
      timestamp: new Date().toISOString()
    }, 500);
  }
};

/**
 * Send push notification to user
 */
async function sendPushNotification(user, bet, betDescription) {
  // This would integrate with FCM/APNS
  // For now, just log
  console.log(`📱 Push notification: ${betDescription} @ ${bet.bookmaker} (${bet.ev_percentage.toFixed(2)}% EV) to user ${user.$id}`);

  // Example FCM integration (requires setup):
  /*
  const message = {
    notification: {
      title: `🔥 +${bet.ev_percentage.toFixed(1)}% EV Detected!`,
      body: `${betDescription} @ ${bet.bookmaker} (${bet.odds > 0 ? '+' : ''}${bet.odds})`
    },
    data: {
      alert_type: 'high_ev',
      game_id: bet.game_id,
      ev_percentage: bet.ev_percentage.toString(),
      bookmaker: bet.bookmaker
    },
    token: user.fcm_token
  };

  await admin.messaging().send(message);
  */
}
