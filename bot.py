import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import os
from datetime import datetime, time
import asyncio
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
VIBE_CHECK_CHANNEL_ID = int(os.getenv("VIBE_CHECK_CHANNEL_ID", 0))  # Set this in .env

# ── Intents ──────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ── Data helpers ─────────────────────────────────────────────────────────────
DATA_FILE = "data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"users": {}, "server": {"total_votes": 0, "mood_counts": {}, "dominant_vibe": "none"}}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ── Mood config ───────────────────────────────────────────────────────────────
MOODS = {
    "hyped":  {"emoji": "🔥", "color": 0xFF4500, "label": "ON FIRE",        "desc": "Energy is through the roof! Keep it going!"},
    "chill":  {"emoji": "😎", "color": 0x00BFFF, "label": "Smooth Sailing", "desc": "Relaxed and vibing. Perfect energy."},
    "dead":   {"emoji": "💀", "color": 0x888888, "label": "Low Energy",     "desc": "Rest up. We'll bounce back."},
    "grumpy": {"emoji": "😤", "color": 0xFF6347, "label": "Rough Day",      "desc": "Hang in there. Be kind to each other."},
    "cozy":   {"emoji": "🌙", "color": 0xDDA0DD, "label": "Cozy Hours",     "desc": "Warm and wholesome vibes only."},
}

def get_dominant_vibe(mood_counts):
    if not mood_counts or all(v == 0 for v in mood_counts.values()):
        return "none"
    return max(mood_counts, key=mood_counts.get)

def build_vibe_bar(mood_counts, total):
    """Build a visual bar showing mood distribution."""
    if total == 0:
        return "No votes yet."
    lines = []
    for mood, info in MOODS.items():
        count = mood_counts.get(mood, 0)
        pct = count / total if total > 0 else 0
        filled = round(pct * 12)
        bar = "█" * filled + "░" * (12 - filled)
        lines.append(f"{info['emoji']} `{bar}` {count} ({int(pct*100)}%)")
    return "\n".join(lines)

# ── /vibe command ─────────────────────────────────────────────────────────────
@tree.command(name="vibe", description="Submit your current vibe to the server mood tracker")
@app_commands.describe(mood="How are you feeling right now?")
@app_commands.choices(mood=[
    app_commands.Choice(name="🔥 Hyped — energized & excited",   value="hyped"),
    app_commands.Choice(name="😎 Chill — relaxed & vibing",       value="chill"),
    app_commands.Choice(name="💀 Dead  — exhausted & burnt out",  value="dead"),
    app_commands.Choice(name="😤 Grumpy — frustrated & rough day",value="grumpy"),
    app_commands.Choice(name="🌙 Cozy  — warm & wholesome",       value="cozy"),
])
async def vibe(interaction: discord.Interaction, mood: app_commands.Choice[str]):
    data = load_data()
    user_id = str(interaction.user.id)

    # Update user data
    prev_mood = data["users"].get(user_id, {}).get("vibe", None)
    data["users"].setdefault(user_id, {"vibe": None, "count": 0})
    data["users"][user_id]["vibe"] = mood.value
    data["users"][user_id]["count"] += 1

    # Update server mood counts
    # If user had a previous mood, subtract it first (swap vote)
    if prev_mood and prev_mood in data["server"]["mood_counts"]:
        data["server"]["mood_counts"][prev_mood] = max(0, data["server"]["mood_counts"].get(prev_mood, 0) - 1)
        data["server"]["total_votes"] = max(0, data["server"]["total_votes"] - 1)

    data["server"]["mood_counts"][mood.value] = data["server"]["mood_counts"].get(mood.value, 0) + 1
    data["server"]["total_votes"] += 1
    data["server"]["dominant_vibe"] = get_dominant_vibe(data["server"]["mood_counts"])

    save_data(data)

    m = MOODS[mood.value]
    dominant = data["server"]["dominant_vibe"]
    dom_info = MOODS.get(dominant, {})

    changed = f"(changed from {MOODS[prev_mood]['emoji']} {prev_mood})" if prev_mood and prev_mood != mood.value else ""

    embed = discord.Embed(
        title=f"{m['emoji']} Vibe recorded!",
        color=m["color"]
    )
    embed.add_field(
        name="Your vibe",
        value=f"**{mood.value.capitalize()}** {changed}",
        inline=True
    )
    embed.add_field(
        name="Server's current vibe",
        value=f"{dom_info.get('emoji','')} **{dominant.capitalize()}**" if dominant != "none" else "No votes yet",
        inline=True
    )
    embed.add_field(
        name="Total votes today",
        value=f"**{data['server']['total_votes']}**",
        inline=True
    )
    embed.set_footer(text="VibePulse • Use /vibe-check to see the full report")
    embed.set_thumbnail(url=interaction.guild.icon.url if interaction.guild.icon else None)

    await interaction.response.send_message(embed=embed)


# ── /vibe-check command ───────────────────────────────────────────────────────
@tree.command(name="vibe-check", description="See the current server mood report")
async def vibe_check(interaction: discord.Interaction):
    data = load_data()
    server = data["server"]
    total = server["total_votes"]
    dominant = server["dominant_vibe"]
    dom_info = MOODS.get(dominant, {})

    embed = discord.Embed(
        title="🎵 Server Vibe Report",
        color=dom_info.get("color", 0x5865F2) if dominant != "none" else 0x5865F2
    )

    if dominant != "none":
        embed.description = (
            f"### The server is currently: {dom_info['emoji']} **{dominant.upper()}**\n"
            f"*{dom_info['label']} — {dom_info['desc']}*"
        )
    else:
        embed.description = "No vibes submitted yet! Be the first with `/vibe`"

    embed.add_field(
        name="Mood Breakdown",
        value=build_vibe_bar(server["mood_counts"], total),
        inline=False
    )
    embed.add_field(name="Total Votes", value=f"**{total}**", inline=True)

    top_mood = dominant.capitalize() if dominant != "none" else "—"
    embed.add_field(name="Dominant Vibe", value=f"**{top_mood}**", inline=True)

    embed.set_footer(text="VibePulse • Vote with /vibe  •  Check your stats with /my-vibe")
    await interaction.response.send_message(embed=embed)


# ── /my-vibe command ──────────────────────────────────────────────────────────
@tree.command(name="my-vibe", description="Check your personal vibe profile")
async def my_vibe(interaction: discord.Interaction):
    data = load_data()
    user_id = str(interaction.user.id)
    user_data = data["users"].get(user_id)

    embed = discord.Embed(title="Your Vibe Profile", color=0x5865F2)
    embed.set_author(name=interaction.user.display_name, icon_url=interaction.user.display_avatar.url)

    if not user_data or not user_data.get("vibe"):
        embed.description = "You haven't submitted a vibe yet!\nUse `/vibe` to get started."
    else:
        mood = user_data["vibe"]
        m = MOODS[mood]
        count = user_data["count"]
        dominant = data["server"]["dominant_vibe"]
        dom_info = MOODS.get(dominant, {})

        matching = dominant == mood
        sync_text = "✅ You're in sync with the server!" if matching else f"The server is feeling {dom_info.get('emoji','')} **{dominant}** — different from you!"

        embed.description = f"### {m['emoji']} Currently feeling: **{mood.capitalize()}**"
        embed.add_field(name="Your vibe label", value=f"*{m['label']}*", inline=True)
        embed.add_field(name="Times voted", value=f"**{count}**", inline=True)
        embed.add_field(name="Server sync", value=sync_text, inline=False)

    embed.set_footer(text="VibePulse • Update anytime with /vibe")
    await interaction.response.send_message(embed=embed, ephemeral=True)


# ── /vibe-reset command (admin only) ─────────────────────────────────────────
@tree.command(name="vibe-reset", description="[Admin] Reset all vibe data for a fresh start")
@app_commands.checks.has_permissions(administrator=True)
async def vibe_reset(interaction: discord.Interaction):
    data = {"users": {}, "server": {"total_votes": 0, "mood_counts": {}, "dominant_vibe": "none"}}
    save_data(data)
    embed = discord.Embed(
        title="🔄 Vibe Data Reset",
        description="All vibe data has been cleared. Fresh start!",
        color=0x5865F2
    )
    embed.set_footer(text="VibePulse • Admin action")
    await interaction.response.send_message(embed=embed)


# ── Daily vibe check task ─────────────────────────────────────────────────────
@tasks.loop(hours=24)
async def daily_vibe_post():
    if VIBE_CHECK_CHANNEL_ID == 0:
        return
    channel = bot.get_channel(VIBE_CHECK_CHANNEL_ID)
    if not channel:
        return

    data = load_data()
    server = data["server"]
    total = server["total_votes"]
    dominant = server["dominant_vibe"]
    dom_info = MOODS.get(dominant, {})

    embed = discord.Embed(
        title="☀️ Daily Vibe Check!",
        description=(
            f"Good morning! How is everyone feeling today?\n\n"
            f"Yesterday's server vibe was: {dom_info.get('emoji', '❓')} **{dominant.capitalize()}**\n\n"
            f"Cast your vote now → `/vibe`"
        ),
        color=0x5865F2
    )
    embed.add_field(name="Yesterday's votes", value=str(total), inline=True)
    embed.set_footer(text="VibePulse • Daily Vibe Check")

    # Reset daily counts
    data["server"]["total_votes"] = 0
    data["server"]["mood_counts"] = {}
    data["server"]["dominant_vibe"] = "none"
    save_data(data)

    await channel.send(embed=embed)


# ── Member join event ─────────────────────────────────────────────────────────
@bot.event
async def on_member_join(member: discord.Member):
    # Try system channel or first available text channel
    channel = member.guild.system_channel
    if not channel:
        for ch in member.guild.text_channels:
            if ch.permissions_for(member.guild.me).send_messages:
                channel = ch
                break
    if not channel:
        return

    embed = discord.Embed(
        title=f"Welcome to {member.guild.name}!",
        description=(
            f"Hey {member.mention}! 👋\n\n"
            f"We track the server's mood here with **VibePulse**.\n"
            f"What's your vibe right now?\n\n"
            f"Use `/vibe` to cast your vote and join the community!"
        ),
        color=0x5865F2
    )
    embed.add_field(
        name="Choose your mood",
        value="🔥 Hyped  •  😎 Chill  •  💀 Dead  •  😤 Grumpy  •  🌙 Cozy",
        inline=False
    )
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(text="VibePulse • Your server's mood tracker")
    await channel.send(embed=embed)


# ── Autoresponder ─────────────────────────────────────────────────────────────
@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    content = message.content.lower()
    if "vibe check" in content or "vibecheck" in content:
        data = load_data()
        dominant = data["server"]["dominant_vibe"]
        total = data["server"]["total_votes"]
        dom_info = MOODS.get(dominant, {})

        if dominant != "none":
            response = (
                f"{dom_info['emoji']} The server is currently feeling **{dominant.capitalize()}** "
                f"— *{dom_info['label']}*\n"
                f"Total votes: **{total}** • Vote with `/vibe`!"
            )
        else:
            response = "No vibes submitted yet! Be the first → `/vibe`"

        await message.channel.send(response)

    await bot.process_commands(message)


# ── Bot ready ─────────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    print(f"✅ VibePulse is online as {bot.user} ({bot.user.id})")
    try:
        synced = await tree.sync()
        print(f"✅ Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"❌ Failed to sync commands: {e}")

    if not daily_vibe_post.is_running():
        daily_vibe_post.start()

    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="the server's vibe 🎵"
        )
    )


if __name__ == "__main__":
    if not TOKEN:
        print("❌ DISCORD_TOKEN not found in .env file!")
    else:
        bot.run(TOKEN)
