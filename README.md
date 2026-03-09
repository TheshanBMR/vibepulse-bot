# 🎵 VibePulse — Discord Mood Tracker Bot

Track your server's emotional energy in real time.

---

## Setup (5 minutes)

### 1. Install Python
Make sure you have Python 3.10+ installed: https://python.org

### 2. Install dependencies
Open a terminal in this folder and run:
```
pip install -r requirements.txt
```

### 3. Create your bot on Discord
1. Go to https://discord.com/developers/applications
2. Click **New Application** → name it **VibePulse**
3. Go to **Bot** tab → click **Reset Token** → copy the token
4. Enable these under **Privileged Gateway Intents**:
   - ✅ Server Members Intent
   - ✅ Message Content Intent
5. Go to **OAuth2 → URL Generator**:
   - Scopes: `bot` + `applications.commands`
   - Permissions: `Send Messages`, `Embed Links`, `Read Message History`, `View Channels`
6. Copy the generated URL → open it → invite the bot to your server

### 4. Configure .env
```
cp .env.example .env
```
Open `.env` and fill in:
- `DISCORD_TOKEN` — your bot token from step 3
- `VIBE_CHECK_CHANNEL_ID` — right-click your #vibe-check channel in Discord → Copy ID
  (You need Developer Mode on: User Settings → Advanced → Developer Mode)

### 5. Run the bot
```
python bot.py
```

You should see:
```
✅ VibePulse is online as VibePulse#1234
✅ Synced 4 slash commands
```

---

## Commands

| Command | Description |
|---|---|
| `/vibe [mood]` | Submit your current mood (hyped/chill/dead/grumpy/cozy) |
| `/vibe-check` | See the full server mood report with visual breakdown |
| `/my-vibe` | Check your personal vibe profile (only you can see it) |
| `/vibe-reset` | Reset all data — Admin only |

## Features

- **Visual mood bar** — shows percentage breakdown of all 5 moods
- **Smart vote swapping** — if you change your vibe, it updates the tally correctly
- **Daily vibe check** — posts automatically every 24 hours in your chosen channel
- **Welcome message** — asks new members to submit their vibe when they join
- **Autoresponder** — replies when someone says "vibe check" in chat
- **Data persistence** — all votes saved to `data.json`, survives restarts

## Running 24/7 on Windows

Use Task Scheduler or just leave the terminal open.

## Running 24/7 on Linux/Mac

Use `screen` or `pm2`:
```bash
# With screen:
screen -S vibepulse
python bot.py
# Ctrl+A then D to detach

# With pm2:
pip install pm2
pm2 start bot.py --interpreter python3
pm2 save
```

---

## File Structure
```
vibepulse/
├── bot.py           ← Main bot code
├── data.json        ← Auto-created, stores all vibe data
├── .env             ← Your secret config (never share this)
├── .env.example     ← Template for .env
├── requirements.txt ← Python dependencies
└── README.md        ← This file
```
