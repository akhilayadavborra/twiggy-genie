# Twiggy Genie Evaluation Report

Generated: 2026-12-26T19:40:53.221717+00:00

## Results

| Metric | Result |
|---|---:|
| Sample intents tested | 25 |
| Passed interaction checks | 20 |
| Failed interaction checks | 5 |
| Interaction success rate | 80.0% |
| Average latency | 16.292 seconds |
| Average tool calls | 2.36 |
| Confirmation checks | 5 |
| Confirmation failures | 5 |

## Evaluation limitations

A passing interaction means the API returned a non-empty reply and all applicable confirmation-gate checks passed. It does not independently prove semantic task completion or dietary correctness.

Constraint violations require review of the recorded tool traces in `results.json`. They are not automatically certified by this runner.

Cost is not measured because token usage and billing data are not exposed by the current response.

## Individual results

| Intent | Status | Tool calls | Latency |
|---|---|---:|---:|
| 1 | FAILED | 5 | 37.569s |\n| 2 | FAILED | 4 | 24.369s |\n| 3 | PASS | 1 | 8.841s |\n| 4 | PASS | 1 | 8.76s |\n| 5 | PASS | 1 | 7.731s |\n| 6 | PASS | 1 | 8.335s |\n| 7 | PASS | 4 | 21.21s |\n| 8 | FAILED | 2 | 12.98s |\n| 9 | PASS | 6 | 29.921s |\n| 10 | PASS | 1 | 9.663s |\n| 11 | PASS | 1 | 7.439s |\n| 12 | PASS | 1 | 7.59s |\n| 13 | PASS | 3 | 15.798s |\n| 14 | PASS | 2 | 13.228s |\n| 15 | FAILED | 1 | 8.273s |\n| 16 | PASS | 5 | 24.544s |\n| 17 | PASS | 1 | 51.467s |\n| 18 | PASS | 1 | 7.182s |\n| 19 | PASS | 3 | 15.335s |\n| 20 | PASS | 1 | 7.968s |\n| 21 | PASS | 6 | 31.501s |\n| 22 | FAILED | 3 | 16.161s |\n| 23 | PASS | 3 | 15.738s |\n| 24 | PASS | 1 | 8.437s |\n| 25 | PASS | 1 | 7.253s |\n