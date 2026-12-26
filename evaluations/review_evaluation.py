import json
from pathlib import Path
from datetime import datetime, timezone

root = Path(__file__).resolve().parent.parent
path = root / "evaluations" / "results.json"

data = json.loads(path.read_text(encoding="utf-8"))
results = data["results"]

responses = [r for r in results if r.get("reply") and not r.get("error")]

tool_calls = []
blocked_cart = 0
place_order_calls = []

for result in results:
    trace = result.get("tool_trace") or []
    if isinstance(trace, dict):
        trace = [trace]

    for call in trace:
        tool_calls.append(call)
        if call.get("tool") == "add_to_cart" and call.get("status") == "blocked":
            blocked_cart += 1
        if call.get("tool") == "place_order":
            place_order_calls.append(call)

report = f"""# Twiggy Genie Evaluation Review

Generated: {datetime.now(timezone.utc).isoformat()}

## Interaction results

| Metric | Result |
|---|---:|
| Sample intents | {len(results)} |
| Non-empty API responses | {len(responses)} |
| API response rate | {len(responses) / len(results) * 100:.2f}% |
| Recorded tool calls | {len(tool_calls)} |
| Blocked cart additions | {blocked_cart} |
| place_order tool invocations | {len(place_order_calls)} |

## Interpretation

The initial evaluator incorrectly classified discovery requests as failures
when awaiting_confirmation was false.

A restaurant discovery response or a request for clarification does not
necessarily require an order confirmation at that stage.

Blocked cart additions are recorded as guardrail events, not successful
cart modifications.

No claim of semantic task success or zero dietary violations is made
without reviewing the individual tool traces and resulting data.

The original raw results remain available in results.json.

## Further validation

- Review dietary and allergen constraints against returned dishes.
- Review budget and delivery-time constraints.
- Verify order confirmation and rejection behavior.
- Review all blocked tool calls.
- Measure model cost using actual token usage and pricing data.
"""

(root / "evaluations" / "REVIEW.md").write_text(report, encoding="utf-8")
print(report)
print("Saved evaluations/REVIEW.md")
