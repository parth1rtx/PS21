#!/usr/bin/env python3
"""
PhishGuard Fusion AI - Demo Script

Run this script to test the API with safe sample cases.
Requires the backend to be running (via docker compose or locally).

Usage:
    python scripts/demo.py                    # Test against localhost:8000
    python scripts/demo.py --base-url URL     # Test against custom URL
    python scripts/demo.py --api-key KEY      # With API key auth
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import httpx


# Safe sample test cases
SAMPLE_CASES = [
    {
        "name": "Legitimate Login Page (GitHub)",
        "description": "A known legitimate login URL",
        "endpoint": "/analyze/url",
        "payload": {"url": "https://github.com/login"},
        "expected_category": "benign",
    },
    {
        "name": "Phishing URL - Typosquatting",
        "description": "PayPal typosquatting with suspicious TLD",
        "endpoint": "/analyze/url",
        "payload": {"url": "http://paypa1-secure.xyz/login?token=abc123"},
        "expected_category": "critical",
    },
    {
        "name": "Phishing Email with Malicious Link",
        "description": "Classic credential harvesting email",
        "endpoint": "/analyze/email",
        "payload": {
            "subject": "Security Alert: Verify Your Account Immediately",
            "body": "Your PayPal account has been compromised. Click here to secure it: http://paypa1-security.xyz/verify",
        },
        "expected_category": "high",
    },
    {
        "name": "Suspicious Email - No URL",
        "description": "Urgent payment request without links (BEC-style)",
        "endpoint": "/analyze/email",
        "payload": {
            "subject": "URGENT: Wire Transfer Required Today",
            "body": "Hi, I need you to process an urgent wire transfer of $15,000 to account 9876543210. This is time-sensitive and confidential. Reply with confirmation.",
        },
        "expected_category": "suspicious",
    },
    {
        "name": "Multimodal - Clean URL + Phishing Email",
        "description": "Benign URL but phishing email content - tests fusion weighting",
        "endpoint": "/analyze/multimodal",
        "payload: {
            "url": "https://example.com",
            "email_subject": "Account Verification Required",
            "email_body": "Your account will be closed. Verify now: http://phishy-site.com/verify",
            "save": "true",
        },
        "expected_category": "suspicious",
    },
    {
        "name": "Multimodal - Phishing URL + Clean Email",
        "description": "Phishing URL with benign email - tests fusion",
        "endpoint": "/analyze/multimodal",
        "payload: {
            "url": "http://microsoft-security-alert.tk/login",
            "email_subject": "Meeting Notes",
            "email_body": "Here are the notes from today's meeting.",
            "save": "true",
        },
        "expected_category": "high",
    },
    {
        "name": "Multimodal - Both Phishing",
        "description": "Strong signals in both URL and email",
        "endpoint": "/analyze/multimodal",
        "payload: {
            "url": "http://amaz0n-verify.xyz/signin",
            "email_subject": "Amazon: Unauthorized Purchase",
            "email_body": "We detected a $599 purchase. If not you, cancel here: http://amaz0n-verify.xyz/cancel",
            "html": "<html><body><a href='http://amaz0n-verify.xyz/cancel'>Cancel Order</a></body></html>",
            "save": "true",
        },
        "expected_category": "critical",
    },
]


def print_header(text: str) -> None:
    print(f"\n{'=' * 60}")
    print(f"  {text}")
    print(f"{'=' * 60}")


def print_case(case: dict[str, Any], index: int) -> None:
    print(f"\n[{index}] {case['name']}")
    print(f"    {case['description']}")
    print(f"    Endpoint: {case['endpoint']}")
    print(f"    Expected: {case['expected_category']}")


def run_test(
    client: httpx.Client,
    case: dict[str, Any],
    index: int,
) -> dict[str, Any]:
    print_case(case, index)

    try:
        if case["endpoint"] == "/analyze/multimodal":
            # Multipart form data
            data = {k: v for k, v in case["payload"].items() if k != "html"}
            files = {}
            if "html" in case["payload"]:
                files["html"] = (None, case["payload"]["html"], "text/plain")
            response = client.post(case["endpoint"], data=data, files=files)
        else:
            response = client.post(case["endpoint"], json=case["payload"])

        response.raise_for_status()
        result = response.json()

        # Determine actual category
        if "fusion" in result:
            actual_category = result["fusion"]["risk_category"]
            score = result["fusion"]["score"]
            missing = result["fusion"].get("missing_modalities", [])
            contributing = result["fusion"].get("contributing_modalities", [])
            print(f"    ✓ Status: {response.status_code}")
            print(f"    Fusion: {actual_category} (score: {score:.2f})")
            print(f"    Contributing: {contributing}")
            if missing:
                print(f"    Missing: {missing}")
            if "analysis_id" in result:
                print(f"    Analysis ID: {result['analysis_id']}")
                print(f"    Saved: {result.get('saved', False)}")
        else:
            # Single modality
            actual_category = result.get("label", "unknown")
            prob = result.get("probability", 0)
            evidence = result.get("evidence", [])
            print(f"    ✓ Status: {response.status_code}")
            print(f"    Label: {actual_category} (prob: {prob:.2f})")
            if evidence:
                print(f"    Evidence: {evidence}")

        # Check expectation
        expected = case["expected_category"]
        if actual_category == expected:
            print(f"    ✓ MATCHES EXPECTED: {expected}")
            passed = True
        else:
            print(f"    ✗ MISMATCH: expected {expected}, got {actual_category}")
            passed = False

        return {
            "case": case["name"],
            "passed": passed,
            "expected": expected,
            "actual": actual_category,
            "response": result,
        }

    except httpx.HTTPStatusError as e:
        print(f"    ✗ HTTP ERROR: {e.response.status_code}")
        print(f"    Response: {e.response.text}")
        return {
            "case": case["name"],
            "passed": False,
            "expected": case["expected_category"],
            "actual": f"HTTP_{e.response.status_code}",
            "error": e.response.text,
        }
    except Exception as e:
        print(f"    ✗ ERROR: {type(e).__name__}: {e}")
        return {
            "case": case["name"],
            "passed": False,
            "expected": case["expected_category"],
            "actual": "ERROR",
            "error": str(e),
        }


def test_health(client: httpx.Client) -> bool:
    print_header("HEALTH CHECK")
    try:
        response = client.get("/health")
        response.raise_for_status()
        health = response.json()
        print(f"Status: {health.get('status')}")
        print(f"Version: {health.get('version')}")
        print(f"Database: {health.get('database')}")
        print(f"Time: {health.get('time')}")
        return health.get("status") == "ok"
    except Exception as e:
        print(f"Health check failed: {e}")
        return False


def test_evaluation(client: httpx.Client) -> None:
    print_header("MODEL EVALUATION")
    try:
        response = client.get("/evaluation")
        response.raise_for_status()
        eval_data = response.json()
        print("URL Model:")
        url = eval_data.get("url", {})
        print(f"  PR-AUC: {url.get('pr_auc'):.4f}")
        print(f"  Recall@1%FPR: {url.get('recall_at_1pct_fpr'):.3f}")
        print("Email Model:")
        email = eval_data.get("email", {})
        print(f"  PR-AUC: {email.get('pr_auc'):.4f}")
        print(f"  Recall@1%FPR: {email.get('recall_at_1pct_fpr'):.3f}")
        print("Fusion (Rule):")
        fusion = eval_data.get("fusion", {})
        print(f"  PR-AUC: {fusion.get('rule_fusion_pr_auc'):.4f}")
        print(f"  Recall@1%FPR: {fusion.get('rule_fusion_recall_at_1pct_fpr'):.3f}")
        print(f"  Not evaluated: {eval_data.get('not_evaluated', [])}")
    except Exception as e:
        print(f"Evaluation fetch failed: {e}")


def test_history(client: httpx.Client) -> None:
    print_header("HISTORY & STATS")
    try:
        # List analyses
        response = client.get("/analyses", params={"limit": 5})
        response.raise_for_status()
        data = response.json()
        print(f"Total analyses: {data['total']}")
        print(f"Showing: {len(data['items'])}")
        for item in data["items"]:
            print(f"  {item['analysis_id'][:8]}... | {item['risk_category']:10} | {item['url_host']}")

        # Stats
        response = client.get("/analyses/stats")
        response.raise_for_status()
        stats = response.json()
        print("\nStats by category:")
        for cat, count in stats["by_category"].items():
            print(f"  {cat:10}: {count}")

    except Exception as e:
        print(f"History test failed: {e}")


def main() -> int:
    parser = argparse.ArgumentParser(description="PhishGuard Fusion AI Demo")
    parser.add_argument(
        "--base-url",
        default="http://localhost:8000/api/v1",
        help="Base API URL (default: http://localhost:8000/api/v1)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="API key for authentication (if enabled)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Request timeout in seconds (default: 30)",
    )
    parser.add_argument(
        "--skip-health",
        action="store_true",
        help="Skip health check",
    )
    args = parser.parse_args()

    print_header("PHISHGUARD FUSION AI - DEMO")
    print(f"API Base URL: {args.base_url}")
    if args.api_key:
        print("API Key: **** (provided)")
    else:
        print("API Key: (none)")

    headers = {}
    if args.api_key:
        headers["X-API-Key"] = args.api_key

    client = httpx.Client(
        base_url=args.base_url,
        headers=headers,
        timeout=args.timeout,
    )

    # Health check
    if not args.skip_health:
        if not test_health(client):
            print("\n✗ Health check failed. Is the backend running?")
            print("  Start with: docker compose up -d")
            print("  Or locally: cd backend && uvicorn app.main:app --reload")
            return 1
    else:
        print("Skipping health check (--skip-health)")

    # Evaluation
    test_evaluation(client)

    # Run sample cases
    print_header(f"RUNNING {len(SAMPLE_CASES)} SAMPLE CASES")
    results = []
    for i, case in enumerate(SAMPLE_CASES, 1):
        result = run_test(client, case, i)
        results.append(result)
        time.sleep(0.2)  # Be nice to rate limiter

    # Summary
    print_header("SUMMARY")
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    print(f"Passed: {passed}/{total}")
    for r in results:
        status = "✓" if r["passed"] else "✗"
        print(f"  {status} {r['case']}: expected={r['expected']}, actual={r['actual']}")

    # History test (if any saves)
    test_history(client)

    print_header("DEMO COMPLETE")
    if passed == total:
        print("All tests passed! ✓")
        return 0
    else:
        print(f"{total - passed} test(s) failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())