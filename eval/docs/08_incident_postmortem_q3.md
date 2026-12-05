# VelaGrid Systems — Incident Postmortem INC-2025-0914

On September 14, 2025, VelaGrid Systems experienced incident INC-2025-0914 lasting 42 minutes from 14:18 UTC to 15:00 UTC.
The outage impacted 31 Growth-tier customers hosted in the us-east-vela region.
No customer telemetry was lost because VG-Edge-400 gateways buffered readings locally during the disruption.
The root cause was telemetry ingestion pool exhaustion triggered by a Redis failover timeout misconfigured to 120 seconds instead of 5 seconds.
As remediation, engineering lowered the Redis failover timeout to 5 seconds and deployed an ingestion circuit breaker via canary rollout.
