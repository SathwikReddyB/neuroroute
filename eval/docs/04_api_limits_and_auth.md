# VelaGrid Systems — Telemetry API v3 Limits and Authentication

All requests to Telemetry API v3 must authenticate using the X-Vela-Key HTTP header.
API keys expire automatically and must be rotated every 90 days.
Rate limits are enforced per organization key: Starter allows 120 requests per minute, Growth allows 600 requests per minute, and Enterprise allows 3,000 requests per minute.
The batch ingestion endpoint accepts a maximum of 500 telemetry events per request.
The maximum uncompressed HTTP request payload size is 2 MB.
Requests exceeding the rate limit receive HTTP status 429 with a Retry-After header in seconds.
