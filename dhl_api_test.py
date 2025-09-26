import requests
import json
from pathlib import Path

# API details
url = "https://api.dhl.com/dgff/transportation/shipment-tracking"

payload = {}
headers = {
    'content-type': 'application/json',
    'DHL-API-Key': '1yovUl2F6AeX0iLnRh8V2MBZLRTbndTg'
}

# Make the API call
response = requests.get(url, headers=headers, data=payload)

# Prepare output path: same directory as this script
output_path = Path(__file__).resolve().parent / "response.json"

# Write the response to a JSON file
try:
    # Try to parse JSON
    data = response.json()
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
except ValueError:
    # Response wasn't JSON; fall back to raw text
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(response.text)

print(f"Response written to: {output_path}")