# Lightstep API Data Structure

## Overview
The Cyberweek Command Center fetches order throughput data from the Lightstep (ServiceNow Cloud Observability) telemetry API. The data represents **orders per minute (OPM) aggregated by country** — it does NOT contain individual order details.

## API Endpoint
```
POST https://api.lightstep.com/public/v0.2/<LIGHTSTEP_ORG>/projects/<LIGHTSTEP_PROJECT>/telemetry/query_timeseries
```

## Authentication
- Header: `authorization: <LIGHTSTEP_KEY>`
- The key is stored in the `LIGHTSTEP_KEY` environment variable

## Settings
| Variable | Example |
|----------|---------|
| `LIGHTSTEP_ORG` | `example-org` |
| `LIGHTSTEP_PROJECT` | `example-project` |
| `LIGHTSTEP_QUERY` | `metric orders_per_minute \| reduce 1m, sum \| group_by ["key"], sum` |
| `LIGHTSTEP_COUNTRY_KEYS` | `101=DE,102=FR,103=IT,104=ES` |

## Request Format
```json
{
  "data": {
    "attributes": {
      "input-language": "uql",
      "oldest-time": "2024-11-29T10:00:00+00:00",
      "youngest-time": "2024-11-29T10:05:00+00:00",
      "output-period": 60,
      "query": "metric orders_per_minute | reduce 1m, sum | group_by [\"key\"], sum"
    }
  }
}
```

- **oldest-time / youngest-time**: ISO 8601 timestamps, typically a 5-minute window
- **output-period**: 60 seconds (1-minute granularity)
- **query**: UQL query fetching the order count metric, reduced to 1-minute sums, grouped by country key

## Response Structure
```json
{
  "data": {
    "type": "...",
    "id": "...",
    "diagnostics": { ... },
    "attributes": {
      "series": [
        {
          "group-labels": ["key=101"],
          "points": [
            [1732874400000, 120],
            [1732874460000, 118]
          ]
        }
      ]
    }
  }
}
```

### Series Entry
Each entry in `series` represents one country:
| Field | Type | Description |
|-------|------|-------------|
| `group-labels` | `string[]` | Array with one element: `"key=<number>"` where number maps to a country |
| `points` | `[number, number][]` | Array of `[timestamp_ms, opm_value]` pairs |

### Data Points
- `points[i][0]`: Unix timestamp in **milliseconds**
- `points[i][1]`: Orders per minute (OPM) count for that 1-minute window
- Typically 5 data points returned (one per minute in the 5-minute window)
- The **last point may contain partial data** (current incomplete minute)

## Country Key Mapping
The numeric keys map to country codes through `LIGHTSTEP_COUNTRY_KEYS`. With the example values:

| Key | Country |
|-----|---------|
| 101 | DE |
| 102 | FR |
| 103 | IT |
| 104 | ES |

The backend counts keys that are not in the mapping as "OTHER"; the exploration script prints them as "UNKNOWN".

## Sample Data
Made-up values, to show the shape after mapping:
- **DE (key=101)**: 120 OPM
- **FR (key=102)**: 80 OPM
- **IT (key=103)**: 60 OPM
- **ES (key=104)**: 40 OPM

## What Is NOT Available
The Lightstep data does **not** include:
- ❌ Individual order details
- ❌ Product category (shoes, shirts, etc.)
- ❌ Order amount / price
- ❌ Customer name
- ❌ Product name
- ❌ Order ID

Only **aggregate order counts per minute per country** are available.

## Implications for the Dashboard
Since only OPM-by-country is available, the Lightstep source must:
1. Convert OPM counts into synthetic individual `Order` objects
2. Use random enrichment for missing fields (amount, category, customer name, product name)
3. Distribute order generation across the polling interval for smooth animation
4. The **country** field is the only real metadata — can be used for geographic distribution display

## Polling Strategy
- Poll every **15 seconds**
- Use last 5 minutes of data
- Take the **max of last 2 data points** to avoid unreliable partial-minute data
- Data latency: ~1-2 minutes behind real-time
