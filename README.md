# Alexa Shopping List to Home Assistant Sync Workaround

> **Upstream fix available.** [PR #83](https://github.com/madmachinations/home-assistant-alexa-shopping-list/pull/83) was merged on January 5, 2026 and fixes both bugs described below. If you're on a recent version of the addon, update first. You may not need this script.
>
> This repo stays up for anyone on an older install, or where the fix doesn't take.

Workaround for [issue #81](https://github.com/madmachinations/home-assistant-alexa-shopping-list/issues/81) where `sensor.alexa_shopping_list_sync` stays "unknown".

## My setup

- Home Assistant Core running in Docker
- Alexa Shopping List Server running in Docker (separate container)
- Both containers on a Docker bridge network

## The problem

The integration has two bugs that cause the sensor to stay "unknown" permanently.

**Bug 1 (asl.py):** The `sync()` method returns early if `.shopping_list.json` doesn't exist:

```python
if os.path.exists(self._hasl_path) == False:
    return False  # Silent return, last_updated never set
```

On a fresh install or with an empty shopping list, `sync()` exits without setting `self.last_updated`. No error is logged. The sensor never moves out of "unknown".

**Bug 2 (server.py):** Unrecognized commands crash the server instead of returning an error:

```python
results = await _route_command(command, arguments)
if len(results) == 2:  # TypeError if results is None
```

## What this does

Bypasses the broken integration and syncs directly:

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

3. Edit `config.json`:
   - `alexa_server`: WebSocket URL of the addon (default: `ws://localhost:4000`)
   - `ha_url`: Your Home Assistant URL
   - `ha_token`: Long-lived access token (Profile -> Security -> Create Token)

4. Run:
   ```bash
   python sync.py
   ```

## Automation

Use cron on Linux to run periodically. Example (every 15 minutes):

```
*/15 * * * * cd /path/to/alexa-ha-sync-workaround && python sync.py >> sync.log 2>&1
```

## Limitations

- One-way sync only (Alexa -> HA)
- Does not sync completed or removed items
- Requires manual scheduling

## License

MIT
