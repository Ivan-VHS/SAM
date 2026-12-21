#!/usr/bin/env python3
"""Cross-platform launch smoke runner. Commands are JSON argv arrays, never shell strings."""
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "windows" if sys.platform.startswith("win") else "macos" if sys.platform == "darwin" else "linux"


def main():
    raw = os.environ.get("IVHS_LAUNCHCHECK_COMMANDS", "[]")
    try:
        checks = json.loads(raw)
    except json.JSONDecodeError as exc:
        print("Invalid launch check JSON: " + str(exc), file=sys.stderr)
        return 2
    if not isinstance(checks, list):
        print("Launch checks must be a JSON array.", file=sys.stderr)
        return 2

    results = []
    probe = subprocess.run(
        [sys.executable, "-c", "print('IVHS_CHILD_PROCESS:PASS')"],
        cwd=ROOT, text=True, capture_output=True, timeout=15, check=False
    )
    results.append({
        "name": "host-process-launch",
        "status": "passed" if probe.returncode == 0 and "IVHS_CHILD_PROCESS:PASS" in probe.stdout else "failed",
        "detail": "Python child process launch"
    })

    for check in checks:
        name = str(check.get("name", "unnamed"))
        enabled = check.get("platforms", ["windows", "linux", "macos"])
        if HOST not in enabled:
            results.append({"name": name, "status": "skipped", "detail": "not enabled on " + HOST})
            continue
        command = check.get("command")
        if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
            print("Invalid argv for check: " + name, file=sys.stderr)
            return 2
        command = [x.replace("{python}", sys.executable) for x in command]
        cwd = (ROOT / check.get("cwd", ".")).resolve()
        try:
            cwd.relative_to(ROOT)
        except ValueError:
            print("Check cwd escapes repository: " + name, file=sys.stderr)
            return 2
        try:
            proc = subprocess.run(
                command, cwd=cwd, text=True, encoding="utf-8", errors="replace",
                capture_output=True, timeout=int(check.get("timeout_seconds", 180)),
                check=False
            )
            expected = int(check.get("expect_exit_code", 0))
            ok = proc.returncode == expected
            expected_text = check.get("stdout_contains")
            if expected_text and expected_text not in proc.stdout:
                ok = False
            results.append({
                "name": name,
                "status": "passed" if ok else "failed",
                "detail": "exit " + str(proc.returncode) + " (expected " + str(expected) + ")",
                "command": command,
                "stdout": (proc.stdout or "")[-6000:],
                "stderr": (proc.stderr or "")[-6000:]
            })
            print(("PASS" if ok else "FAIL") + " " + name)
            if proc.stdout:
                print(proc.stdout[-3000:])
            if proc.stderr:
                print(proc.stderr[-3000:], file=sys.stderr)
        except (OSError, subprocess.TimeoutExpired) as exc:
            results.append({"name": name, "status": "failed", "detail": str(exc)})
            print("FAIL " + name + ": " + str(exc), file=sys.stderr)

    if not checks and os.environ.get("IVHS_ALLOW_EMPTY", "0") not in {"1", "true", "yes"}:
        print("No application launch checks configured; refusing a false-green result.", file=sys.stderr)
        return 2

    passed = sum(x["status"] == "passed" for x in results)
    failed = sum(x["status"] == "failed" for x in results)
    skipped = sum(x["status"] == "skipped" for x in results)
    report = {
        "schema": "ivhs.platform-launchcheck.v1",
        "repository": os.environ.get("GITHUB_REPOSITORY", ""),
        "sha": os.environ.get("GITHUB_SHA", ""),
        "platform": HOST,
        "platform_release": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "summary": {"passed": passed, "failed": failed, "skipped": skipped},
        "checks": results
    }
    Path(".ivhs-launchcheck-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## IVHS cross-platform launch check\n\n")
            stream.write("- Host: " + HOST + " / " + platform.machine() + "\n")
            stream.write("- Passed: " + str(passed) + " · Failed: " + str(failed) + " · Skipped: " + str(skipped) + "\n\n")
            for result in results:
                stream.write("- " + result["status"].upper() + ": " + result["name"] + " — " + result.get("detail", "") + "\n")
    print("RESULT: " + str(passed) + " passed, " + str(failed) + " failed, " + str(skipped) + " skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
