import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord import app_commands

TOKEN = (Path(__file__).parent / "token.txt").read_text().strip()
_guild_raw = (Path(__file__).parent / "guild.txt").read_text().strip()
GUILD_ID = int(_guild_raw) if _guild_raw else None

STATS_DIR = Path(__file__).parent / "stats"


def _read(filename):
    p = STATS_DIR / filename
    # atomic writes from server ensure we always read a complete file
    if not p.exists():
        return None
    text = p.read_text().strip()
    return json.loads(text) if text else None


def _fmt_runtime(total_minutes):
    h = int(total_minutes // 60)
    m = total_minutes % 60
    return f"{h}h {m:.2f}m"


class Bot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
        else:
            await self.tree.sync()


bot = Bot()


@bot.tree.command(name="online", description="Show currently online players")
async def online(interaction: discord.Interaction):
    data = _read("online_players.json")
    if not data:
        await interaction.response.send_message("No players online.")
        return
    rows = "\n".join(f"  {name}" for name in data)
    await interaction.response.send_message(f"```\nOnline ({len(data)})\n{'─'*20}\n{rows}\n```")


@bot.tree.command(name="playtime", description="Show playtime for all players")
@discord.app_commands.describe(showall="Show players with less than 1 hour of playtime")
async def playtime(interaction: discord.Interaction, showall: bool = False):
    data = _read("playtime_data.json")
    if not data:
        await interaction.response.send_message("No playtime data yet.")
        return
    sorted_data = sorted(data.items(), key=lambda x: x[1], reverse=True)
    if not showall:
        sorted_data = [(name, mins) for name, mins in sorted_data if mins >= 60]
    if not sorted_data:
        await interaction.response.send_message("No players with over 1 hour of playtime.")
        return
    rows = "\n".join(f"  {name:<20} {_fmt_runtime(mins)}" for name, mins in sorted_data)
    await interaction.response.send_message(f"```\n{'Player':<20} {'Playtime'}\n{'─'*35}\n{rows}\n```")


@bot.tree.command(name="runtime", description="Show total server runtime")
async def runtime(interaction: discord.Interaction):
    data = _read("runtime_data.json")
    if not data:
        await interaction.response.send_message("No runtime data yet.")
        return
    await interaction.response.send_message(
        f"```\nTotal uptime:   {_fmt_runtime(data['total_minutes'])}\n"
        f"Active (players online): {_fmt_runtime(data['active_minutes'])}\n```"
    )


@bot.tree.command(name="status", description="Show whether the server is running")
async def status(interaction: discord.Interaction):
    running = subprocess.run(["pgrep", "-f", "server.py"], capture_output=True).returncode == 0
    await interaction.response.send_message("Server is **online** ✅" if running else "Server is **offline** ❌")


@bot.tree.command(name="schedule", description="Show upcoming server events")
async def schedule(interaction: discord.Interaction):
    p = Path(__file__).parent / "stats" / "schedule.json"
    if not p.exists():
        await interaction.response.send_message("No schedule file found.")
        return
    text = p.read_text().strip()
    events = json.loads(text) if text else []
    if not events:
        await interaction.response.send_message("Schedule is empty.")
        return

    now = datetime.now(timezone.utc)
    parsed = []
    for e in events:
        dt = datetime.fromisoformat(e["date"])
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        parsed.append((dt, e["text"]))
    parsed.sort(key=lambda x: x[0])

    def fmt_relative(delta):
        total_seconds = int(delta.total_seconds())
        if total_seconds < 86400:
            h, rem = divmod(total_seconds, 3600)
            m = rem // 60
            return f"*Starts in {h} hrs & {m} mins*"
        else:
            days = total_seconds // 86400
            h = (total_seconds % 86400) // 3600
            return f"*Starts in {days} days & {h} hrs*"

    def fmt_event(dt, label, past=False):
        ts = int(dt.timestamp())
        delta = dt - now
        if past:
            paren = "*Past*"
        elif delta.total_seconds() <= 7 * 86400:
            paren = fmt_relative(delta)
        else:
            paren = ""
        suffix = f" ({paren})" if paren else ""
        return f"- **<t:{ts}:f>**{suffix} — **{label}**"

    upcoming = [e for e in parsed if e[0] >= now]
    past = [e for e in parsed if e[0] < now]

    parts = []
    parts.append("**Upcoming Events**")
    parts += [fmt_event(dt, label) for dt, label in upcoming] or ["*None*"]
    parts.append("")
    parts.append("**Past Events**")
    parts += [fmt_event(dt, label, past=True) for dt, label in past] or ["*None*"]

    await interaction.response.send_message("\n".join(parts))


@bot.tree.command(name="help", description="Show available commands")
async def help(interaction: discord.Interaction):
    await interaction.response.send_message(
        "```\n"
        "/online     show currently online players\n"
        "/playtime   show playtime for all players\n"
        "/runtime    show total server runtime\n"
        "/schedule   show upcoming server events\n"
        "/status     show whether the server is running\n"
        "/help       show this message\n"
        "```"
    )


bot.run(TOKEN)
