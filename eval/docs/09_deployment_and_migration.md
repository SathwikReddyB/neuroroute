# VelaGrid Systems — Deployment and Migration Guide

Standard Enterprise customer onboarding takes 6 weeks from contract signature to production cutover.
Weeks 1 and 2 cover substation inventory discovery and network firewall approvals.
Weeks 3 and 4 cover VG-Edge-400 gateway provisioning and TLS certificate issuance.
Week 5 runs shadow telemetry alongside the customer's existing SCADA system.
Week 6 completes production cutover and decommissions legacy polling scripts.
Gateways must run firmware version v4.12.0 or higher before migrating to Telemetry API v3.
Customers retain a 14-day rollback window to Telemetry API v2 after cutover.
