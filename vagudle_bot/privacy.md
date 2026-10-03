# Privacy Policy for Vagudle Bot

**Last Updated:** October 3, 2026

Thank you for using **Vagudle Bot**. This Privacy Policy explains what information is collected when the Bot interacts with you, how it is used, how long it is kept, and your rights regarding that data.

By interacting with Vagudle Bot, you agree to the practices described in this policy.

> This policy covers the Discord bot only. The Vagudle website and apps have their own [Privacy Policy](https://vagudle.king-tajin.dev/privacy).

---

## 1. Data We Collect & How We Use It

### Commands & Interactions
Vagudle Bot provides slash commands for playing Vagudle through Discord, including challenges, duels, the daily word, and leaderboards. When you use a command, the Bot processes:

* **Discord User ID:** Used to identify you for gameplay, leaderboard entries, and DM delivery.
* **Discord Username/Display Name:** Used to show you in embeds such as leaderboards and duel challenges.
* **Server and Channel IDs:** Used to know where a command was run and where to post daily-word messages.
* **Command Input:** Any options you provide (word length, difficulty, opponent selection, etc.) are used only to run the requested command.

If you mention the Bot or send it a Direct Message, it replies with an information message. The content of those messages is not stored.

### Persistent Game Data (Cloudflare D1)
To support duels, the daily word, and leaderboards, the following is stored until you request its deletion (see Section 3), except where a shorter period is stated:

* **Duel results:** Discord User ID, duel identifier, the secret word, word length, dictionary type, guess limit, whether you won, guesses used, and start and completion times. Duel records that are never completed are deleted automatically after 24 hours.
* **Duel leaderboards:** Discord User ID, matches played, matches won, and the Discord User IDs of opponents you have beaten or lost to.
* **Group streaks:** The ID of the server or group playing the daily word, current and best streak, and the last date played.
* **Daily leaderboard:** A Vagudle account identifier, username, wins, losses, and streaks. This is recorded by the Vagudle website and only read by the Bot to display it.
* **Daily attempts:** A Vagudle account identifier, date, platform, server or group ID, and start and completion times. This is recorded by the Vagudle website and is used by the Bot to find which servers played today and to send reminders. It is **automatically deleted after 7 days**.

### Temporary Data (Cloudflare KV)
The following is stored for a limited time and then deleted automatically:

* **Activity duel data (24 hours):** When a Vagudle Activity duel is launched, a payload containing your Discord User ID, the duel identifier, the word, word length, dictionary type, guess limit, and creation time is stored so the duel can load inside the Discord Activity.
* **Daily progress (2 days):** For each server or group playing the daily word, the Bot stores each player's Discord User ID, Vagudle account identifier, which guess numbers they have made, whether they finished and won, guesses used, and the colour pattern of their guesses (never the words guessed), plus the IDs of the channel and message the Bot posted.
* **Completed duel markers (7 days):** A duel identifier only, used to avoid processing the same duel result twice.

The Bot also keeps one overall counter of duels played, which contains no personal data.

### Server Settings
* **Daily channel:** When a server administrator runs `/vagudle_daily_channel`, the Bot stores the server ID and the chosen channel ID. This is kept until it is changed or deleted on request.
* **Welcome record:** After the Bot sends its welcome message, it stores the server ID and the time, so the message is not sent twice.

Removing the Bot from a server does not automatically delete this data. A server administrator can request its deletion (see Section 3).

### Welcome Message When the Bot Is Added
When the Bot joins a server, it tries to send a short welcome message. If the Bot has the View Audit Log permission, it looks in the audit log to find who added it and sends that person a Direct Message. If that is not possible, it sends the message to the server owner, and if that also fails, to the server's system channel. The audit log is only used to identify who added the Bot, and nothing from it is stored.

### Messages the Bot Posts
Some Bot messages are visible to other members of a server:

* **Daily word progress and reminders:** Posted in the channel chosen by a server administrator. They mention each player and show whether they won or lost, their number of guesses, the colour pattern of their guesses, and the group streak.
* **Duel challenges and leaderboards:** Show display names and game statistics.

### Direct Messages
The Bot sends Direct Messages for game-related notifications, such as duel results and duel expiry notices, and for the welcome message described above. The content is generated from the game data described in this policy and is not stored anywhere else.

### Temporary Logs
To maintain performance and debug errors, the Bot uses temporary operational logging:

* Basic request metadata (User IDs, usernames, server and channel IDs, command usage, delivery status) may be transiently logged to assist with debugging. Malformed requests received by the Bot may be logged with their contents.
* **Retention:** These logs are transient and are automatically rotated out. They are not used to build long-term user profiles beyond the persistent game data described above.

---

## 2. Infrastructure & Data Security

* **Network Infrastructure:** The Bot receives webhook traffic from the Vagudle web app (vagudle.king-tajin.dev) through a **Cloudflare Tunnel**, authenticated with a shared secret header to ensure only the Vagudle web app can trigger the Bot.
* **Data Storage:** Duel results, leaderboard records, group streaks, and daily attempts are stored in **Cloudflare D1**. Daily progress, activity duel data, and server settings are stored in **Cloudflare KV**.
* **Log Storage:** All temporary operational logs are stored securely on a dedicated, private server managed directly by the developer.
* **Other Network Requests:** The Bot periodically downloads Vagudle's public word lists from GitHub and sends operational status checks to an uptime monitor. No user data is included in either.
* **Data Sharing:** We **never** sell, trade, or share any user data or message content with third-party advertisers or external entities. Cloudflare and Discord are used solely as infrastructure and are subject to [Cloudflare's Privacy Policy](https://www.cloudflare.com/privacypolicy/) and [Discord's Privacy Policy](https://discord.com/privacy).
* **Purpose Limitation:** Data is used only to run the game features described above and is not used for analytics, advertising, or profiling.

---

## 3. Data Deletion & User Rights

You have the right to request access to, correction of, or deletion of any data associated with you. Email **developer@king-tajin.dev** with your Discord User ID and the request.

* **Persistent Game Data:** To delete or correct duel results, leaderboard records, or streak data associated with your Discord User ID, send an email.
* **Temporary Data:** Activity duel data, daily progress, and duel markers expire automatically. If you need them removed sooner, send an email with your Discord User ID and the approximate time of the session.
* **Server Settings:** Server administrators can request deletion of their server's stored daily channel and welcome record by emailing the server ID.
* **Temporary Logs:** To request immediate purging of any transient logs associated with your Discord User ID, send an email.
* **Processing:** All deletion requests are processed promptly.

Server administrators can remove the Bot from their server at any time.

---

## 4. Children

Vagudle Bot is not intended for anyone below the minimum age required to use Discord in their country. We do not knowingly collect data from such users. If you believe this has happened, please contact us so we can delete it.

---

## 5. Changes to This Policy

We may update this policy from time to time. The "Last Updated" date at the top shows when it last changed, and continued use of the Bot after a change means you accept the updated policy.

---

## 6. Contact and Support

If you have questions about this policy, please reach out via:

* **Email:** developer@king-tajin.dev or support@king-tajin.dev
* **Official Website:** [king-tajin.dev](https://king-tajin.dev)
* **Feedback:** [Feedback Form](https://king-tajin.dev/feedback)
