#!/usr/bin/env python3
"""
Explore the Lightstep API response structure for the Cyberweek Command Center.
Fetches OPM (orders per minute) data and documents the response format.

Usage:
    LIGHTSTEP_KEY=<key> python scripts/explore_lightstep.py

Set LIGHTSTEP_ORG, LIGHTSTEP_PROJECT, LIGHTSTEP_QUERY and LIGHTSTEP_COUNTRY_KEYS
to point it at your own data.
"""

import json
import os
import sys
from datetime import UTC, datetime, timedelta

import requests


def fetch_lightstep_data():
    ls_key = os.environ.get("LIGHTSTEP_KEY")
    if not ls_key:
        print("ERROR: LIGHTSTEP_KEY environment variable not set")
        sys.exit(1)

    headers = {
        "accept": "application/json",
        "authorization": ls_key,
        "content-type": "application/json",
    }

    oldest_time = (datetime.now(UTC) - timedelta(minutes=5)).isoformat(timespec="seconds")
    youngest_time = datetime.now(UTC).isoformat(timespec="seconds")

    data = {
        "data": {
            "attributes": {
                "input-language": "uql",
                "oldest-time": oldest_time,
                "youngest-time": youngest_time,
                "output-period": 60,
                "query": LIGHTSTEP_QUERY,
            }
        }
    }

    print(f"Fetching data from Lightstep API...")
    print(f"  Time range: {oldest_time} to {youngest_time}")

    response = requests.post(
        f"https://api.lightstep.com/public/v0.2/{LIGHTSTEP_ORG}/projects/{LIGHTSTEP_PROJECT}/telemetry/query_timeseries",
        headers=headers,
        json=data,
    )

    print(f"  Status: {response.status_code}")

    if response.status_code != 200:
        print(f"  Error: {response.text}")
        # Save error response too
        with open("./tmp/lightstep-error.json", "w") as f:
            json.dump({"status": response.status_code, "body": response.text}, f, indent=2)
        sys.exit(1)

    return response.json()


# Which Lightstep data to read, for example LIGHTSTEP_COUNTRY_KEYS="101=DE,102=FR"
LIGHTSTEP_ORG = os.environ.get("LIGHTSTEP_ORG", "example-org")
LIGHTSTEP_PROJECT = os.environ.get("LIGHTSTEP_PROJECT", "example-project")
LIGHTSTEP_QUERY = os.environ.get(
    "LIGHTSTEP_QUERY",
    'metric orders_per_minute | reduce 1m, sum | group_by ["key"], sum',
)
COUNTRY_MAPPING = {
    int(key): country
    for key, country in (
        pair.split("=")
        for pair in os.environ.get(
            "LIGHTSTEP_COUNTRY_KEYS", "101=DE,102=FR,103=IT,104=ES"
        ).split(",")
    )
}


def analyze_response(data):
    """Analyze and print the data structure."""
    print("\n=== RESPONSE STRUCTURE ANALYSIS ===\n")

    # Top-level keys
    print(f"Top-level keys: {list(data.keys())}")

    if "data" in data:
        print(f"data keys: {list(data['data'].keys())}")

        if "attributes" in data["data"]:
            attrs = data["data"]["attributes"]
            print(f"data.attributes keys: {list(attrs.keys())}")

            if "series" in attrs:
                series = attrs["series"]
                print(f"\nNumber of series (countries): {len(series)}")

                if len(series) > 0:
                    first = series[0]
                    print(f"\nFirst series entry keys: {list(first.keys())}")
                    print(f"  group-labels: {first.get('group-labels', 'N/A')}")

                    points = first.get("points", [])
                    print(f"  Number of data points: {len(points)}")
                    if len(points) > 0:
                        print(f"  First point format: {points[0]}")
                        print(f"  Point[0] = timestamp (epoch seconds): {points[0][0]}")
                        print(f"  Point[1] = value (OPM count): {points[0][1]}")

                    # Show all series labels
                    print(f"\n--- All Series Labels ---")
                    for s in series:
                        labels = s.get("group-labels", [])
                        pts = s.get("points", [])
                        label_str = ",".join(labels)
                        # Try to parse country
                        try:
                            key_val = int(label_str.split("=")[1]) if "=" in label_str else None
                            country = COUNTRY_MAPPING.get(key_val, "UNKNOWN") if key_val else "N/A"
                        except (ValueError, IndexError):
                            country = "PARSE_ERROR"

                        latest_val = pts[-1][1] if pts else "no data"
                        print(f"  {label_str:20s} -> Country: {country:15s} | Latest OPM: {latest_val}")

                    # Check for any additional fields beyond group-labels and points
                    all_keys = set()
                    for s in series:
                        all_keys.update(s.keys())
                    print(f"\n--- All fields in series entries ---")
                    print(f"  {all_keys}")

            # Check for other attributes
            non_series_attrs = {k: v for k, v in attrs.items() if k != "series"}
            if non_series_attrs:
                print(f"\n--- Other attributes (non-series) ---")
                for k, v in non_series_attrs.items():
                    val_preview = str(v)[:200] if not isinstance(v, (int, float, bool)) else v
                    print(f"  {k}: {val_preview}")

    print("\n=== END ANALYSIS ===")


def main():
    data = fetch_lightstep_data()

    # Save full response
    with open("./tmp/lightstep-response.json", "w") as f:
        json.dump(data, f, indent=2)
    print("Full response saved to ./tmp/lightstep-response.json")

    analyze_response(data)


if __name__ == "__main__":
    main()
