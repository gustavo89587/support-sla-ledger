# Support SLA Ledger

An offline Python CLI for support teams to review first-response and resolution SLAs from ticket events. It groups events into tickets, validates each lifecycle, and reports elapsed minutes and SLA breaches at a reproducible reporting cutoff.

## Run

Requires Python 3.10+; no dependencies.

```sh
python sla_ledger.py examples/tickets.csv --as-of 2026-01-15T11:00:00Z
python -m unittest discover -v
```

CSV columns: `ticket_id,priority,event,timestamp`. Events are `opened`, `responded`, and `resolved`. Timestamps must carry a UTC offset. Rows may arrive out of order; duplicate lifecycle events and impossible sequences are rejected. Events after the cutoff do not count. Targets in elapsed minutes (response / resolution): urgent 15 / 120; high 60 / 480; normal 240 / 1440. Exactly at the target is in SLA. The output preserves open tickets as pending until they breach.

All example events are fictional. This CLI reads only the specified local CSV and does not call external services. Do not put customer or production data into the repository. Licensed under Apache-2.0.
