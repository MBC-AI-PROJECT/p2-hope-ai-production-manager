"""Verify Communication Agent reads against the local development server on port 8000."""
import argparse
import asyncio
from datetime import datetime, timezone
from getpass import getpass
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
AGENT = HERE.parent / "agent-service"
sys.path.insert(0, str(AGENT))

from backend_adapter import BackendAdapter
from backend_registry import HttpToolRegistry
from communication_agent import AgentError, load_package
from model_adapter import ToolCall

PROJECT = "PRJ-001"
BASE_URL = "http://127.0.0.1:8000"


async def verify(read_token, report):
    request = {"project_id": PROJECT, "expected_project_revision": 1, "mode": "demo", "workflow": "intake"}
    backend = BackendAdapter(base_url=BASE_URL, read_token=read_token, project_ids={PROJECT},
                             allow_network=True, allow_writes=False, timeout=10)
    try:
        registry = HttpToolRegistry(request, backend, load_package()["schemas"])
        args = {"project_id": PROJECT}
        report["stage"] = "B04"
        project = await registry.invoke(ToolCall("read_project", "get_project", args))
        report["revision"] = project["data"]["revision"]
        report["stage"] = "B06"
        page = await registry.invoke(ToolCall("read_emails", "get_project_emails", args))
        ids = [item["email_id"] for item in page["data"]["items"]]
        if ids != ["EML-001"] or page["data"]["next_cursor"] is not None:
            raise ValueError("Unexpected development seed")
        report.update(email_ids=ids, status="PASS", stage="complete")
    finally:
        report["requests"] = backend.events
        await backend.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=HERE / 'results')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    report = {"started_utc": now.isoformat(), "server": BASE_URL, "project_id": PROJECT,
              "status": "FAIL", "stage": "setup"}
    token = getpass("Temporary read token: ")
    try:
        asyncio.run(verify(token, report))
    except AgentError as error:
        report.update(error=error.code, http_status=getattr(error, "http_status", None))
    except Exception as error:
        report["error"] = type(error).__name__
    result = output / f"agent-read-{now:%Y%m%dT%H%M%S%fZ}.json"
    with result.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
    print(report["status"], "|", report["stage"], "|", report.get("error", "PRJ-001 / EML-001"))
    print("Evidence:", result.name)
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
