#!/usr/bin/env python3
"""
Alexa -> Home Assistant Shopping List Sync Workaround

Workaround for https://github.com/madmachinations/home-assistant-alexa-shopping-list/issues/81
when the sensor.alexa_shopping_list_sync stays "unknown".

This script connects directly to the addon's WebSocket server and syncs items
to Home Assistant's shopping list via the REST API.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

import httpx
import websockets

# Config loading
CONFIG_FILE = Path(__file__).parent / "config.json"


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)

    # Fall back to environment variables
    ha_token = os.environ.get("HA_TOKEN")
    if not ha_token:
        print("Error: No config.json and HA_TOKEN env var not set")
        print("Copy config.example.json to config.json and fill in your values")
        sys.exit(1)

    return {
        "alexa_server": os.environ.get("ALEXA_SERVER", "ws://localhost:4000"),
        "ha_url": os.environ.get("HA_URL", "http://localhost:8123"),
        "ha_token": ha_token,
    }


async def get_alexa_list(server_uri: str) -> list[str]:
    try:
        async with websockets.connect(server_uri) as ws:
            await ws.send(json.dumps({"command": "get_list", "args": {}}))
            response = await ws.recv()
            data = json.loads(response)
            if data.get("error") is None:
                items = data.get("result", [])
                print(f"Fetched {len(items)} items from Alexa")
                return items
            print(f"Error from Alexa server: {data.get('error')}")
            return []
    except ConnectionRefusedError:
        print(f"Error: Cannot connect to Alexa server at {server_uri}")
        print("Make sure the Alexa Shopping List addon is running")
        return []
    except Exception as e:
        print(f"Error connecting to Alexa server: {e}")
        return []


async def get_ha_shopping_list(client: httpx.AsyncClient, ha_url: str, headers: dict) -> list[dict]:
    try:
        resp = await client.get(f"{ha_url}/api/shopping_list", headers=headers)
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 401:
            print("Error: Invalid Home Assistant token")
            return []
        else:
            print(f"Error fetching HA shopping list: {resp.status_code}")
            return []
    except httpx.ConnectError:
        print(f"Error: Cannot connect to Home Assistant at {ha_url}")
        return []


async def add_item_to_ha(client: httpx.AsyncClient, ha_url: str, headers: dict, item: str) -> bool:
    try:
        resp = await client.post(
            f"{ha_url}/api/shopping_list/item",
            headers={**headers, "Content-Type": "application/json"},
            json={"name": item}
        )
        return resp.status_code == 200
    except Exception as e:
        print(f"Error adding '{item}': {e}")
        return False


async def sync_alexa_to_ha(config: dict) -> None:
    print("Starting Alexa -> HA shopping list sync...")

    alexa_items = await get_alexa_list(config["alexa_server"])
    if not alexa_items:
        print("No items from Alexa (or connection failed)")
        return

    headers = {"Authorization": f"Bearer {config['ha_token']}"}

    async with httpx.AsyncClient() as client:
        ha_items = await get_ha_shopping_list(client, config["ha_url"], headers)
        ha_names = {item["name"].lower() for item in ha_items}

        added = 0
        for item in alexa_items:
            if item.lower() not in ha_names:
                if await add_item_to_ha(client, config["ha_url"], headers, item):
                    print(f"  Added: {item}")
                    added += 1

        print(f"Done. Added {added} new items to HA.")


async def main():
    config = load_config()
    await sync_alexa_to_ha(config)


if __name__ == "__main__":
    asyncio.run(main())
