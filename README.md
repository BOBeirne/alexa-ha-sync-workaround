# Alexa Shopping List to Home Assistant Sync Workaround

Temporary workaround for [madmachinations/home-assistant-alexa-shopping-list#81](https://github.com/madmachinations/home-assistant-alexa-shopping-list/issues/81) where `sensor.alexa_shopping_list_sync` stays "unknown".

## My Setup

- Home Assistant Core running in Docker
- Alexa Shopping List Server running in Docker (separate container)
- Both containers on a Docker bridge network

## The Problem

The official addon's custom integration has a bug in `asl.py` where the `sync()` method silently returns early if `.shopping_list.json` doesn't exist:

```python
if os.path.exists(self._hasl_path) == False:
    return False  # Silent return, last_updated never set
```

This means if you have a fresh HA install or an empty shopping list, `sync()` returns immediately without ever setting `self.last_updated`, and the sensor stays "unknown" forever. No error is logged.

Additionally, `server.py` has a bug where unrecognized commands crash the server instead of returning an error:

```python
results = await _route_command(command, arguments)
if len(results) == 2:  # TypeError if results is None
```

## What This Does

This script bypasses the broken integration and syncs directly:
1. Connects to the addon's WebSocket server (port 4000)
2. Fetches items from your Alexa shopping list
3. Adds new items to Home Assistant's shopping list via REST API

## Prerequisites

- [Alexa Shopping List Server addon](https://github.com/madmachinations/home-assistant-alexa-shopping-list) installed and authenticated
- Home Assistant's built-in Shopping List integration enabled
- A long-lived access token from Home Assistant

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Copy the example config:
   ```bash
   cp config.example.json config.json
   ```

3. Edit `config.json` with your values:
   - `alexa_server`: WebSocket URL of the addon (default: `ws://localhost:4000`)
   - `ha_url`: Your Home Assistant URL
   - `ha_token`: Long-lived access token (Profile -> Security -> Create Token)

4. Run the sync:
   ```bash
   python sync.py
   ```

## Automation

To run periodically, use cron (Linux/WSL) or Task Scheduler (Windows).

Example cron (every 15 minutes):
```
*/15 * * * * cd /path/to/alexa-ha-sync-workaround && python sync.py >> sync.log 2>&1
```

## Current Limitations

- One-way sync only (Alexa -> HA)
- Does not sync completed/removed items
- Requires manual scheduling

## Contributing

PRs welcome for:
- Bidirectional sync (HA -> Alexa)
- Completed item handling
- Continuous watch mode

## License

MIT
