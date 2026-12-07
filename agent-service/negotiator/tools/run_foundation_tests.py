"""Foundation 및 기존 의존성 테스트의 실제 결과를 로컬 JSON으로 기록한다."""
import importlib.metadata
import importlib.util
import io
import json
from pathlib import Path
import platform
import sqlite3
import sys
import time
import unittest
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]


class EvidenceResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def startTest(self, test):
        self.started = time.perf_counter()
        self.current_status = "PASS"
        super().startTest(test)

    def addFailure(self, test, err):
        self.current_status = "FAIL"
        super().addFailure(test, err)

    def addError(self, test, err):
        self.current_status = "FAIL"
        super().addError(test, err)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self.current_status = "FAIL"
        super().addSubTest(test, subtest, err)

    def addSkip(self, test, reason):
        self.current_status = "NOT_TESTED"
        super().addSkip(test, reason)

    def stopTest(self, test):
        self.records.append({"test_id": test.id(), "status": self.current_status,
                             "seconds": round(time.perf_counter()-self.started, 6)})
        super().stopTest(test)


def run(suite):
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=EvidenceResult).run(suite)
    return {"tests": result.testsRun, "passed": sum(r["status"] == "PASS" for r in result.records),
            "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
            "successful": result.wasSuccessful(), "records": result.records, "output": stream.getvalue()}


if __name__ == "__main__":
    foundation = run(unittest.defaultTestLoader.discover(str(ROOT / "tests")))
    dependency_path = ROOT.parent / "test_negotiator_jcs_dependency_step02a.py"
    spec = importlib.util.spec_from_file_location("dependency_regression", dependency_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    dependency = run(unittest.defaultTestLoader.loadTestsFromModule(module))
    evidence = {
        "executed_at_kst": datetime.now(timezone(timedelta(hours=9))).isoformat(),
        "scope": "STEP 02-A Foundation 및 기존 JCS 회귀; 전체 NEG-T01~T42 아님",
        "python_executable": sys.executable, "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "packages": dict(sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())),
        "foundation": foundation, "dependency": dependency,
    }
    destination = ROOT / "evidence" / "test_results.json"
    destination.parent.mkdir(exist_ok=True)
    destination.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: {k: v for k, v in value.items() if k not in ("records", "output")}
                      for key, value in (("foundation", foundation), ("dependency", dependency))}))
    if not foundation["successful"]:
        print(foundation["output"])
    if not dependency["successful"]:
        print(dependency["output"])
    raise SystemExit(0 if foundation["successful"] and dependency["successful"] else 1)
