import requests

import os

def send_discord_notification(webhook_url, pokemon_name, location=None, screenshot_path=None):
    """
    Sends a notification to a Discord channel via webhook, optionally with a screenshot.
    Args:
        webhook_url (str): The Discord webhook URL.
        pokemon_name (str): Name of the encountered Pokémon.
        location (str, optional): Location of the encounter.
        screenshot_path (str, optional): Path to screenshot file to attach.
    """
    message = f"A desired Pokémon has been encountered: {pokemon_name}!"
    if location:
        message += f" Location: {location}"
    data = {
        "content": message
    }
    files = None
    if screenshot_path and os.path.exists(screenshot_path):
        files = {"file": open(screenshot_path, "rb")}
    try:
        response = requests.post(webhook_url, data=data, files=files)
        if files:
            files["file"].close()
        if response.status_code not in (200, 204):
            print(f"Failed to send notification: {response.status_code} {response.text}")
        else:
            print("Notification sent to Discord!")
    except Exception as e:
        print(f"Error sending Discord notification: {e}")
    finally:
        # Clean up screenshot file if it exists
        if screenshot_path and os.path.exists(screenshot_path):
            try:
                os.remove(screenshot_path)
            except Exception as e:
                print(f"Failed to delete screenshot: {e}")

# Example usage:
# send_discord_notification(
#     webhook_url="YOUR_WEBHOOK_URL",
#     pokemon_name="Pikachu",
#     location="Viridian Forest"
# )
