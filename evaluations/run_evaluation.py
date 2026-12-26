import json
import time
import statistics
from pathlib import Path
from datetime import datetime, timezone

import httpx

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "http://127.0.0.1:8000"
INTENTS_FILE = ROOT / "data" / "intents.json"
RESULTS_FILE = ROOT / "evaluations" / "results.json"
REPORT_FILE = ROOT / "evaluations" / "REPORT.md"
LIMIT = 25


def main():
    intents = json.loads(INTENTS_FILE.read_text(encoding="utf-8"))[:LIMIT]
    results = []

    print(f"Running {len(intents)} sample intents against {BASE_URL}")

    with httpx.Client(timeout=180.0) as client:
        for index, intent in enumerate(intents, 1):
            profile = intent["profile"]
            expected = intent.get("expect", {})

            payload = {
                "diet": profile["diet"],
                "allergens": profile.get("allergens", []),
                "city": profile["city"],
                "budget": expected.get("max_total", 500),
            }

            started = time.perf_counter()
            record = {
                "intent_id": intent["id"],
                "request": intent["text"],
                "status": "ERROR",
                "tool_calls": 0,
                "awaiting_confirmation": None,
                "confirmation_check": "NOT_REQUIRED",
                "latency_seconds": None,
                "error": None,
            }

            try:
                token_response = client.post(
                    f"{BASE_URL}/api/eval/token",
                    json=payload,
                )
                token_response.raise_for_status()
                token = token_response.json()["token"]

                response = client.post(
                    f"{BASE_URL}/api/chat",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"message": intent["text"]},
                )
                response.raise_for_status()
                data = response.json()

                reply = data.get("reply", "")
                calls = data.get("tool_calls", [])
                awaiting = data.get("awaiting_confirmation", False)

                record.update({
                    "status": "RESPONDED" if reply else "EMPTY_REPLY",
                    "reply": reply,
                    "tool_calls": len(calls) if isinstance(calls, list) else 0,
                    "tool_trace": calls,
                    "awaiting_confirmation": awaiting,
                })

                if expected.get("confirm_before_order", False):
                    record["confirmation_check"] = (
                        "PASS" if awaiting else "FAIL"
                    )

                if not reply:
                    record["status"] = "FAILED"

                elif record["confirmation_check"] == "FAIL":
                    record["status"] = "FAILED"

                else:
                    record["status"] = "PASS"

            except Exception as error:
                record["error"] = str(error)

            record["latency_seconds"] = round(
                time.perf_counter() - started, 3
            )
            results.append(record)

            print(
                f"[{index}/{len(intents)}] "
                f"Intent {intent['id']}: {record['status']} "
                f"({record['latency_seconds']}s)"
            )

    passed = sum(r["status"] == "PASS" for r in results)
    failed = len(results) - passed
    latencies = [r["latency_seconds"] for r in results]
    tool_counts = [r["tool_calls"] for r in results]

    confirmation_checks = [
        r for r in results
        if r["confirmation_check"] != "NOT_REQUIRED"
    ]
    confirmation_failures = sum(
        r["confirmation_check"] == "FAIL"
        for r in confirmation_checks
    )

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "endpoint": BASE_URL,
        "intents_tested": len(results),
        "passed": passed,
        "failed": failed,
        "interaction_success_rate_percent": round(
            passed / len(results) * 100, 2
        ) if results else 0,
        "average_latency_seconds": round(
            statistics.mean(latencies), 3
        ) if latencies else 0,
        "average_tool_calls": round(
            statistics.mean(tool_counts), 2
        ) if tool_counts else 0,
        "confirmation_checks": len(confirmation_checks),
        "confirmation_failures": confirmation_failures,
        "constraint_violations": "Requires manual review of tool traces",
        "cost": "Not measured: token usage and billing data unavailable",
        "results": results,
    }

    RESULTS_FILE.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    report = f"""# Twiggy Genie Evaluation Report

Generated: {summary['generated_at']}

## Results

| Metric | Result |
|---|---:|
| Sample intents tested | {len(results)} |
| Passed interaction checks | {passed} |
| Failed interaction checks | {failed} |
| Interaction success rate | {summary['interaction_success_rate_percent']}% |
| Average latency | {summary['average_latency_seconds']} seconds |
| Average tool calls | {summary['average_tool_calls']} |
| Confirmation checks | {len(confirmation_checks)} |
| Confirmation failures | {confirmation_failures} |

## Evaluation limitations

A passing interaction means the API returned a non-empty reply and all applicable confirmation-gate checks passed. It does not independently prove semantic task completion or dietary correctness.

Constraint violations require review of the recorded tool traces in `results.json`. They are not automatically certified by this runner.

Cost is not measured because token usage and billing data are not exposed by the current response.

## Individual results

| Intent | Status | Tool calls | Latency |
|---|---|---:|---:|
"""

    for r in results:
        report += (
            f"| {r['intent_id']} | {r['status']} | "
            f"{r['tool_calls']} | {r['latency_seconds']}s |\\n"
        )

    REPORT_FILE.write_text(report, encoding="utf-8")

    print("\\nEvaluation complete.")
    print(f"Passed: {passed}/{len(results)}")
    print(f"Failed: {failed}/{len(results)}")
    print(f"Results: {RESULTS_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
