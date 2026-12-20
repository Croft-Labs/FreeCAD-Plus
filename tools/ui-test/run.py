# SPDX-License-Identifier: LGPL-2.1-or-later
"""Launch UI checks in a separate FreeCAD process with a disposable profile."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path, help="Path to the FreeCAD Plus GUI executable")
    parser.add_argument("--artifacts", type=Path, help="Parent directory for retained test runs")
    args = parser.parse_args()
    executable = args.executable.resolve()
    if not executable.is_file():
        parser.error(f"GUI executable not found: {executable}")

    parent = args.artifacts.resolve() if args.artifacts else None
    if parent is not None:
        parent.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="freecad-ui-test-", dir=parent))
    profile = output / "profile"
    profile.mkdir()
    macro = output / "run.FCMacro"
    source = Path(__file__).resolve().parent
    macro.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(source)!r})\n"
        "from save_checks import start\n"
        f"start({str(output)!r})\n",
        encoding="utf-8",
    )
    env = dict(
        os.environ,
        FREECAD_USER_HOME=str(profile),
        FREECAD_USER_DATA=str(profile / "data"),
        FREECAD_USER_TEMP=str(profile / "temp"),
        PYTHONDONTWRITEBYTECODE="1",
    )
    print(f"UI test artifacts: {output}", flush=True)
    report = output / "results.json"
    command = [
        str(executable), "-u", str(profile / "user.cfg"),
        "-s", str(profile / "system.cfg"), str(macro),
    ]
    exit_code = 1
    with (output / "freecad.log").open("wb") as log:
        try:
            process = subprocess.run(
                command, cwd=output, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=150,
            )
            exit_code = process.returncode
        except subprocess.TimeoutExpired:
            print("FreeCAD did not finish in 150 seconds. See freecad.log for startup output.")
    if not report.exists():
        print(f"The GUI suite produced no report (launcher exit {exit_code}). See freecad.log.")
        return 1
    result = json.loads(report.read_text(encoding="utf-8"))
    for case in result["checks"]:
        print(f'{case["status"].upper()} {case["name"]} ({case["seconds"]:.2f}s)')
        if "error" in case:
            print(case["error"])
    if "error" in result:
        print(result["error"])
    return 0 if result["ok"] and exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
