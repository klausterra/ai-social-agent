"""Últimas execuções do workflow N8N."""
from __future__ import annotations

import httpx

from config import N8N_API_KEY, N8N_BASE_URL

WF_ID = "pM2JJONmBCfgz1re"
HEADERS = {"X-N8N-API-KEY": N8N_API_KEY}


def main() -> None:
    r = httpx.get(
        f"{N8N_BASE_URL}/api/v1/executions",
        headers=HEADERS,
        params={"workflowId": WF_ID, "limit": 5},
        timeout=30,
    )
    r.raise_for_status()
    for ex in r.json().get("data", []):
        eid = ex["id"]
        print(f"\n=== exec {eid} | {ex.get('status')} | {ex.get('startedAt')} ===")
        detail = httpx.get(
            f"{N8N_BASE_URL}/api/v1/executions/{eid}",
            headers=HEADERS,
            params={"includeData": "true"},
            timeout=60,
        ).json()
        run_data = detail.get("data", {}).get("resultData", {}).get("runData", {})
        for node, runs in run_data.items():
            if not runs:
                continue
            run = runs[0]
            err = run.get("error")
            if err:
                print(f"  FAIL {node}: {err.get('message', err)}")
            elif "LinkedIn" in node or "Instagram" in node:
                out = (run.get("data") or {}).get("main", [[]])
                keys = list((out[0][0].get("json") or {}).keys())[:6] if out and out[0] else []
                print(f"  OK   {node}: {keys}")


if __name__ == "__main__":
    main()
