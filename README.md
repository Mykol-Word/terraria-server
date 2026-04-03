# terraria-server

Terraria server with playtime/runtime tracking and a Discord bot, running on Ubuntu Server.

## Relevant Files

- `server.py` — launches the server, updates stats
- `server_bot.py` — Discord bot
- `stats/` — tracked server statistics (JSON)
- `server-files/` — Terraria server binary and config

## Setup

Set up and activate a venv. Install dependencies.
```
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Copy the example stats files and remove the `example_` prefix, emptying them or leaving their default values. Do the same for the service files, removing the `example-` prefix and updating the paths and user to match your system.

e.g.
```
cp stats/example_online_players.json stats/online_players.json  # repeat for other stats files
cp example-terraria.service terraria.service                    # repeat for other service files
```

## Credentials

Add a `token.txt` file containing your Discord bot token and a `guild.txt` file containing your server's guild ID:

e.g.
```
echo "your-token-here" > token.txt
echo "your-guild-id-here" > guild.txt
```

## Running

Use the provided systemd service files or run directly:

```
python server.py
python server_bot.py
```
