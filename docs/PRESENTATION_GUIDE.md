# Team presentation and demonstration (8 minutes)
| Time | Speaker | Slide or action | Say |
|---|---|---|---|
| 0:00 | M1 | The problem: pipeline down, totals do not match | What NovaMart needs every morning |
| 0:45 | M1 | Architecture diagram, then run profiling | Four sources, what the profile reveals |
| 1:45 | M2 | Open rejected_records.csv | Rules, reasons, review flags, net_sales formula |
| 3:00 | M3 | reset-db, batch1 twice, batch2 incremental | Keys, upsert, why nothing duplicates |
| 4:30 | M3 | Stop MySQL, run, restart, rerun | Local log, recovery, partial load |
| 5:45 | M4 | reconcile, scorecard, SQL reports | source = valid + rejected |
| 6:45 | M4 | Dashboard | Live MySQL data |
| 7:30 | All | Limitations and questions | One thing each member would improve |

Likely questions: *Why chunks and not one transaction?* It bounds rework and lets us show
partial-load recovery safely. *Why partial_success?* Bad rows are quarantined, not hidden.
*What makes reruns safe?* order_id primary key, compare-then-write, and per-chunk transactions.

Rehearse once with `--reset-db` first. INC-06 also needs an empty database.
