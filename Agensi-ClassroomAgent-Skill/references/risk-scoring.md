# Risk scoring method

`calculate_urgency.py` uses deterministic arithmetic. Each scored factor is in [0,1]:

| Factor | Weight | Values |
|---|---:|---|
| Time pressure | 0.50 | no deadline 0.35; overdue 1.00; ≤1 day 0.95; ≤3 days 0.80; ≤7 days 0.60; ≤14 days 0.40; >14 days 0.20 |
| Complexity | 0.25 | low 0.20; medium 0.55; high 0.90; unknown 0.50 |
| Estimated workload | 0.15 | `min(hours / 12, 1)`; unknown 0.50 |
| Existing workload | 0.10 | `min(hours / 20, 1)`; unknown 0.00 |

Missing information adds 0.15 when estimated hours are absent, 0.10 when the description is absent, and 0.10 when the deadline is absent. Weighted sum plus penalty is clipped to [0,1], rounded to two decimals. Bands: low <0.35, medium 0.35–0.69, high ≥0.70. These are transparent planning heuristics, not calibrated probabilities or a guarantee of a grade/outcome.

Day thresholds use elapsed time; fractional days are retained in output. Date-only deadlines are interpreted at the end of the local date. ISO timestamps with offsets are converted to local time for comparison. Naive date-times use the executing machine's local timezone, so clarify timezone for cross-zone deadlines. If current time / timezone is uncertain, state it.

Run with JSON on stdin, for example:

```sh
python scripts/calculate_urgency.py <<'JSON'
{"deadline":"2027-02-12","estimated_hours":5,"complexity":"medium","existing_workload_hours":2,"description":"Write a lab report"}
JSON
```
