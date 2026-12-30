# SPDX-License-Identifier: LGPL-2.1-or-later
"""Launch UI checks in a separate FreeCAD process with a disposable profile."""

import argparse
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET

if os.name == "nt":
    import msvcrt
    from windows_resources import WindowsJob, available_memory, isolated_desktop
else:
    import fcntl

    def available_memory():
        return None


ROUTES = ("file-menu", "toolbar", "ctrl-s", "save-as")
REPOSITORY = Path(__file__).resolve().parents[2]
WORKSPACE = next(
    (parent for parent in REPOSITORY.parents
     if (parent / "ai-instructions" / "CODEX_WORKSPACE_RULES.md").is_file()),
    REPOSITORY.parent,
)
TEMP_ROOT = WORKSPACE / "_temp builds"
PROJECT = "freecad-plus"
POLL_SECONDS = 0.25
HEARTBEAT_SECONDS = 2
MIN_AVAILABLE_BYTES = 768 * 1024**2


@contextmanager
def local_run_lock(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".local-run.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError("Another local UI harness run is active") from error
        yield


class RunReport:
    def __init__(self, file, run_id):
        self.file = file
        self.run_id = run_id
        self.last_completed_action = None
        self.last_progress = time.monotonic()
        self.offset = 0

    def write(self, event, **fields):
        row = {"schema_version": 1, "project_id": PROJECT, "run_id": self.run_id,
               "timestamp": datetime.now(timezone.utc).isoformat(), "event": event, **fields}
        print(json.dumps(row), file=self.file, flush=True)

    def read_progress(self, path):
        try:
            with path.open("rb") as journal:
                journal.seek(self.offset)
                data = journal.read(8193)
        except FileNotFoundError:
            return
        if len(data) > 8192 or self.offset + len(data) > 65536:
            raise RuntimeError("The child progress journal exceeded its reporting budget")
        complete = data.rfind(b"\n") + 1
        for line in data[:complete].splitlines():
            progress = json.loads(line)
            if progress["event"] == "action_completed":
                self.last_completed_action = progress["action"]
            self.last_progress = time.monotonic()
            self.write(**progress)
        self.offset += complete


def stop_process(process, job):
    if job is not None:
        job.terminate()
    elif os.name != "nt":
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    elif process.poll() is None:
        process.kill()
    process.wait(timeout=3)
    if job is not None:
        deadline = time.monotonic() + 3
        while job.active_processes() and time.monotonic() < deadline:
            time.sleep(0.05)
        return job.active_processes() == 0
    return True


def supervise(command, output, env, cancellation, args, report):
    started = time.monotonic()
    last_heartbeat = started
    lowest_available = available_memory()
    peak_memory = None
    reason = None
    exit_code = None
    cleanup = "no-process"
    process = job = None
    journal = output / "progress.jsonl"
    launch = ExitStack()
    try:
        if lowest_available is not None and lowest_available < MIN_AVAILABLE_BYTES:
            return "blocked", "low-host-memory", exit_code, cleanup, peak_memory, lowest_available
        with (output / "freecad.log").open("wb") as log:
            if args.hidden:
                process, job = launch.enter_context(isolated_desktop(command, output, env, log))
            else:
                options = ({"creationflags": subprocess.BELOW_NORMAL_PRIORITY_CLASS}
                           if os.name == "nt" else {"start_new_session": True})
                process = subprocess.Popen(command, cwd=output, env=env, stdout=log,
                                           stderr=subprocess.STDOUT, **options)
                if os.name == "nt":
                    job = WindowsJob(process.pid)
        report.write("app_started", pid=process.pid)
        while process.poll() is None:
            report.read_progress(journal)
            now = time.monotonic()
            if job is not None:
                peak_memory = max(filter(None, (peak_memory, job.peak_memory())), default=None)
            memory = available_memory()
            if memory is not None:
                lowest_available = min(lowest_available or memory, memory)
            if cancellation.exists():
                reason = "stop-requested"
            elif memory is not None and memory < MIN_AVAILABLE_BYTES:
                reason = "low-host-memory"
            elif now - started >= args.timeout:
                reason = "run-timeout"
            elif now - report.last_progress >= args.step_timeout:
                reason = "no-workflow-progress"
            if reason is not None:
                break
            if now - last_heartbeat >= HEARTBEAT_SECONDS:
                report.write("heartbeat", elapsed_seconds=round(now - started, 3),
                             last_completed_action=report.last_completed_action,
                             seconds_since_progress=round(now - report.last_progress, 3),
                             available_host_memory_bytes=memory)
                last_heartbeat = now
            time.sleep(POLL_SECONDS)
        report.read_progress(journal)
    except KeyboardInterrupt:
        reason = "keyboard-interrupt"
    except (OSError, RuntimeError, ValueError) as error:
        reason = "launcher-error"
        print(f"UI harness supervision failed: {error}", file=sys.stderr)
        report.write("launcher_failed", error_type=type(error).__name__)
    finally:
        if process is not None:
            try:
                cleanup = "stopped" if stop_process(process, job) else "failed"
                exit_code = process.returncode
            except (OSError, subprocess.TimeoutExpired) as error:
                cleanup = "failed"
                print(f"UI harness cleanup failed: {error}", file=sys.stderr)
            finally:
                if job is not None and not args.hidden:
                    job.close()
        launch.close()
    status = "failed" if reason == "launcher-error" or cleanup == "failed" else "cancelled"
    if reason is None:
        status = "completed" if exit_code == 0 and cleanup == "stopped" else "failed"
    return status, reason, exit_code, cleanup, peak_memory, lowest_available


def seed_theme(source, target):
    """Merge only appearance values into the disposable profile."""
    groups = ("Root", "BaseApp", "Preferences")
    prefs = ET.parse(source).find("/".join(f"FCParamGroup[@Name='{name}']" for name in groups))
    if prefs is None or prefs.find("FCParamGroup[@Name='MainWindow']") is None:
        raise RuntimeError("The selected preferences file has no MainWindow group")

    # Both FreeCAD themes derive the selected tab fill from View/BackgroundColor.
    # Leave navigation, graphics hardware, window state and PLM settings alone.
    fields = (
        ("MainWindow", "FCText", ("Theme", "QtStyle", "StyleSheet", "OverlayActiveStyleSheet")),
        ("Themes", "FCUInt", ("ThemeAccentColor1", "ThemeAccentColor2", "ThemeAccentColor3")),
        ("View", "FCUInt", (
            "BackgroundColor", "BackgroundColor2", "BackgroundColor3", "BackgroundColor4",
            "SketchEdgeColor", "SketchVertexColor", "DefaultShapeLineColor", "DefaultShapeVertexColor",
            "ConstructionColor", "CreateLineColor", "EditedEdgeColor", "EditedVertexColor",
        )),
        ("View", "FCBool", ("Simple", "Gradient", "RadialGradient", "UseBackgroundColorMid")),
    )
    tree = ET.parse(target) if target.exists() else ET.ElementTree(ET.Element("FCParameters"))

    def group(parent, name):
        child = parent.find(f"FCParamGroup[@Name='{name}']")
        return child if child is not None else ET.SubElement(parent, "FCParamGroup", Name=name)

    dest = tree.getroot()
    for name in groups:
        dest = group(dest, name)
    for section, tag, names in fields:
        for name in names:
            key = f"{tag}[@Name='{name}']"
            setting = prefs.find(f"FCParamGroup[@Name='{section}']/{key}")
            if setting is None:
                continue
            parent = group(dest, section)
            item = parent.find(key)
            if item is None:
                item = ET.SubElement(parent, tag, Name=name)
            if tag == "FCText":
                item.text = setting.text
            else:
                item.set("Value", setting.attrib["Value"])
    tree.write(target, encoding="utf-8", xml_declaration=True)


def run(args, reports):
    run_id = str(uuid.uuid4())
    output = args.artifacts.resolve() / f"freecad-ui-test-{run_id}"
    output.mkdir(parents=True)
    profile = output / "profile"
    profile.mkdir()
    temporary = profile / "temp"
    temporary.mkdir()
    model = None
    if args.p51_copy_of is not None:
        model = output / "P51-disposable.cadprt"
        shutil.copyfile(args.p51_copy_of, model)
    if args.plm_startup:
        from launch_checks import seed
        seed(args.executable.resolve(), profile, output, args.plm_startup, args.fixture,
             first_project=args.p51_first_project, project_actions=args.plm_project_actions,
             latest_child=args.latest_child)
    if args.p51_plm_profile:
        from p51_plm_setup import seed_profile
        seed_profile(args.p51_plm_profile, profile, output, live=args.p51_live_revision is not None)
    if args.appearance_from is not None:
        seed_theme(args.appearance_from, profile / "user.cfg")
    macro = output / "run.FCMacro"
    source = Path(__file__).resolve().parent
    macro.write_text(
        "import sys, traceback\n"
        f"sys.path.insert(0, {str(source)!r})\n"
        "try:\n"
        "    from save_checks import start\n"
        f"    start({str(output)!r}, {args.routes!r}, {args.controlled_stall!r}, {bool(model)!r})\n"
        "except Exception:\n"
        "    traceback.print_exc()\n"
        "    from PySide6.QtWidgets import QApplication\n"
        "    QApplication.exit(1)\n",
        encoding="utf-8",
    )
    env = dict(
        os.environ,
        FREECAD_USER_HOME=str(profile),
        FREECAD_USER_DATA=str(profile / "data"),
        FREECAD_USER_TEMP=str(temporary),
        TEMP=str(temporary),
        TMP=str(temporary),
        TMPDIR=str(temporary),
        PLUS_TEST_DIR=str(output),
        PYTHONDONTWRITEBYTECODE="1",
    )
    if args.plm_startup or (args.p51_plm_profile and args.p51_live_revision is None):
        env["LOCALAPPDATA"] = str(profile / "local")
    if args.p51_live_revision is not None:
        env["PLUS_P51_EXPECTED_REVISION"] = str(args.p51_live_revision)
    if args.p51_section_plan is not None:
        env["PLUS_P51_SECTION_PLAN"] = str(args.p51_section_plan.resolve())
    if args.module_path is not None:
        source = args.module_path.resolve()
        overlay = profile / "data" / "Mod" / source.name
        shutil.copytree(source, overlay, ignore=shutil.ignore_patterns("__pycache__"))
        env["PLUS_TEST_MODULE_PATH"] = str(overlay)
    print(f"UI test artifacts: {output}", flush=True)
    central = reports / f"{run_id}.jsonl"
    cancellation = reports / f"{run_id}.stop"
    command = [
        str(args.executable.resolve()), "-u", str(profile / "user.cfg"),
        "-s", str(profile / "system.cfg"), "--log-file", str(output / "freecad-native.log"),
        str(macro),
    ]
    with central.open("x", encoding="utf-8") as file:
        report = RunReport(file, run_id)
        print(f"UI test report: {central}", flush=True)
        report.write("run_started", workflow="p51-ui-harness", checks=args.routes,
                     display_mode="hidden" if args.hidden else "visible", controlled_stall=args.controlled_stall)
        status, reason, exit_code, cleanup, peak_memory, lowest_available = supervise(
            command, output, env, cancellation, args, report,
        )
        result = None
        if status == "completed":
            try:
                result = json.loads((output / "results.json").read_text(encoding="utf-8"))
                status = "passed" if result["ok"] else "failed"
            except (OSError, ValueError, KeyError) as error:
                status, reason = "failed", "missing-or-invalid-results"
                report.write("results_failed", error_type=type(error).__name__)
        report.write("run_finished", status=status, reason=reason, app_exit_code=exit_code,
                     cleanup=cleanup, last_completed_action=report.last_completed_action,
                     possible_hang=reason == "no-workflow-progress" and not args.controlled_stall,
                     peak_app_working_set_bytes=peak_memory,
                     min_available_host_memory_bytes=lowest_available)
        try:
            cancellation.unlink(missing_ok=True)
        except OSError as error:
            print(f"Could not remove the run's stop request: {error}", file=sys.stderr)
    if result is not None:
        for case in result["checks"]:
            print(f'{case["status"].upper()} {case["name"]} ({case["seconds"]:.2f}s)')
            if "error" in case:
                print(case["error"])
        if "error" in result:
            print(result["error"])
    if status != "passed":
        print(f"UI harness {status}: {reason or 'see run artifacts'}. Cleanup: {cleanup}.")
    return {"passed": 0, "cancelled": 2}.get(status, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path, nargs="?", help="Path to the FreeCAD Plus GUI")
    parser.add_argument("--artifacts", type=Path, default=TEMP_ROOT / "FreeCAD-Plus" / "ui-test",
                        help="Parent directory for retained test runs")
    parser.add_argument("--report-root", type=Path, default=TEMP_ROOT / "ui-harness-reports")
    parser.add_argument("--smoke", action="store_true", help="Open and dismiss the real File menu")
    parser.add_argument("--nearby-selection", action="store_true",
                        help="Check sketch selection, local variables and display-distance ordering")
    parser.add_argument("--image-label", action="store_true",
                        help="Edit and reopen a disposable image through History and the task panel")
    parser.add_argument("--sketch-guide-priority", action="store_true",
                        help="Pick sketch geometry overlapping the axes and origin in a disposable document")
    parser.add_argument("--external-intersection", action="store_true",
                        help="Check linked intersections at crossings and endpoints in a disposable sketch")
    parser.add_argument("--picker-focus", action="store_true", help="Check replacement picks after Clear and Remove on disposable geometry")
    parser.add_argument("--plane-methods", action="store_true", help="Check all nine plane definitions")
    parser.add_argument("--task-footer", action="store_true",
                        help="Check the Extrude action row while its fields scroll")
    parser.add_argument("--components-batch", action="store_true",
                        help="Check batch visibility and deletion in Assembly and History")
    parser.add_argument("--reference-crop", action="store_true",
                        help="Check reference image cropping, Undo and reopening")
    parser.add_argument("--controlled-stall", action="store_true", help="Exercise cancellation")
    parser.add_argument("--p51-copy-of", type=Path, metavar="CADPRT",
                        help="Dimension the fuselage sketch in a disposable copy of the P-51 working model")
    parser.add_argument("--p51-attach", action="store_true",
                        help="Map the Station A sketch in a disposable linked assembly; requires --p51-copy-of")
    parser.add_argument("--p51-point-roundtrip", action="store_true",
                        help="Edit a stored OML spline point on a disposable P-51 copy and reopen")
    parser.add_argument("--p51-splines", action="store_true",
                        help="Test editing existing P-51 splines and their right-click menu")
    parser.add_argument("--p51-plm-profile", type=Path, metavar="USER.CFG",
                        help="Open and inspect the current P-51 revision through a disposable PLM catalog")
    parser.add_argument("--repair-p51-inlet", action="store_true",
                        help="Exercise the P-51 inlet spline repair on a disposable checkout")
    parser.add_argument("--check-in-p51-inlet", type=uuid.UUID, metavar="EXPECTED_REVISION",
                        help="Apply and check in the verified inlet repair to a confirmed live revision")
    parser.add_argument("--smooth-p51-upper", action="store_true",
                        help="Exercise the upper fuselage and tail spline edits on a disposable checkout")
    parser.add_argument("--check-in-p51-upper", type=uuid.UUID, metavar="EXPECTED_REVISION",
                        help="Check in the verified upper profile edits to a confirmed live revision")
    parser.add_argument("--p51-section-plan", type=Path, metavar="SECTIONS.JSON",
                        help="Attach and trace the supplied P-51 station references with the harness")
    parser.add_argument("--check-in-p51-sections", type=uuid.UUID, metavar="EXPECTED_REVISION",
                        help="Check the verified station sections into the confirmed live revision")
    parser.add_argument("--spline-toolbar", action="store_true",
                        help="Verify that the Sketch ribbon opens the new B-spline task")
    parser.add_argument("--property-editor", action="store_true",
                        help="Check inline dimension commits, cancellation and focus loss during recompute")
    parser.add_argument("--spline-creation", action="store_true",
                        help="Create and edit B-spline drafts in both sketch modes")
    parser.add_argument("--plm-startup", choices=("configured", "unconfigured", "unavailable"),
                        help="Test Croft PLM/Start startup and the document-tab plus button")
    parser.add_argument("--fixture", type=Path, metavar="CADPRT",
                        help="Saved CAD archive for a disposable configured PLM catalog")
    parser.add_argument("--latest-child", type=Path, metavar="CADPRT",
                        help="Later version of the same child for --plm-project-actions")
    parser.add_argument("--plm-checkout-readonly", action="store_true",
                        help="Check Out a disposable revision after opening it read-only")
    parser.add_argument("--plm-child-sketch", action="store_true",
                        help="Edit and reopen a checked-out spline without modifying the owning assembly")
    parser.add_argument("--plm-save-snapshot", action="store_true",
                        help="Save an edited child from a disposable read-only assembly")
    parser.add_argument("--p51-first-project", action="store_true",
                        help="Create the first project around a disposable assembly containing the P-51 fixture")
    parser.add_argument("--plm-project-actions", action="store_true",
                        help="Exercise rolling project roots and checkout from a superseded assembly child")
    parser.add_argument("--hidden", action="store_true", help="Run Windows GUI input on a private desktop")
    parser.add_argument("--module-path", type=Path, help="Copy a module into the disposable profile as a source overlay")
    parser.add_argument("--appearance-from", type=Path, metavar="USER.CFG",
                        help="Seed only appearance settings in the disposable profile")
    parser.add_argument("--stop", type=uuid.UUID, metavar="RUN_ID", help="Cancel a running check")
    parser.add_argument("--step-timeout", type=float, default=20)
    parser.add_argument("--timeout", type=float, default=150)
    args = parser.parse_args()
    root = args.report_root.resolve()
    reports = root / PROJECT
    try:
        if args.stop is not None:
            report = reports / f"{args.stop}.jsonl"
            if not report.is_file():
                parser.error("No report exists for that run ID under the selected report root")
            if b'"event": "run_finished"' in report.read_bytes():
                parser.error("That harness run has already finished")
            (reports / f"{args.stop}.stop").touch()
            print(f"Stop requested for {args.stop}")
            return 0
        if args.executable is None or not args.executable.is_file():
            parser.error("Provide the path to an existing FreeCAD Plus GUI executable")
        if args.hidden and os.name != "nt":
            parser.error("--hidden requires Windows")
        if args.module_path is not None and not args.module_path.is_dir():
            parser.error("--module-path requires an existing directory")
        if args.p51_first_project and args.plm_startup != "configured":
            parser.error("--p51-first-project requires --plm-startup configured and a saved P-51 --fixture")
        if args.latest_child and (not args.plm_project_actions or not args.latest_child.is_file()):
            parser.error("--latest-child requires --plm-project-actions and an existing file")
        if args.plm_project_actions and (args.plm_startup != "configured" or args.p51_first_project
                                          or args.plm_child_sketch or args.plm_save_snapshot
                                          or args.plm_checkout_readonly):
            parser.error("--plm-project-actions requires a dedicated --plm-startup configured run")
        if args.plm_checkout_readonly and args.plm_startup != "configured":
            parser.error("--plm-checkout-readonly requires --plm-startup configured and --fixture")
        if args.plm_child_sketch and (args.plm_startup != "configured" or args.plm_save_snapshot
                                      or args.plm_checkout_readonly or args.p51_first_project):
            parser.error("--plm-child-sketch requires a dedicated --plm-startup configured run with --fixture")
        if args.plm_save_snapshot and args.plm_startup != "configured":
            parser.error("--plm-save-snapshot requires --plm-startup configured and --fixture")
        if not (0 < args.step_timeout <= args.timeout <= 300):
            parser.error("Timeouts must satisfy 0 < step timeout <= total timeout <= 300 seconds")
        if args.p51_copy_of is not None and (
            not args.p51_copy_of.is_file() or args.p51_copy_of.suffix.casefold() != ".cadprt"
            or args.smoke or args.controlled_stall or args.components_batch or args.picker_focus or args.plane_methods or args.plm_startup or args.spline_toolbar
        ):
            parser.error("--p51-copy-of requires an existing .cadprt and a dedicated run")
        if args.p51_attach and (args.p51_copy_of is None or args.p51_splines):
            parser.error("--p51-attach requires --p51-copy-of and a dedicated run")
        if args.p51_point_roundtrip and (not args.p51_copy_of or args.p51_splines or args.p51_attach):
            parser.error("--p51-point-roundtrip requires a dedicated --p51-copy-of run")
        if args.p51_splines and args.p51_copy_of is None:
            parser.error("--p51-splines requires --p51-copy-of")
        if args.repair_p51_inlet and not args.p51_plm_profile:
            parser.error("--repair-p51-inlet requires --p51-plm-profile")
        if args.check_in_p51_inlet is not None and not args.repair_p51_inlet:
            parser.error("--check-in-p51-inlet requires --repair-p51-inlet")
        if args.smooth_p51_upper and (not args.p51_plm_profile or args.repair_p51_inlet):
            parser.error("--smooth-p51-upper requires a dedicated --p51-plm-profile run")
        if args.check_in_p51_upper is not None and not args.smooth_p51_upper:
            parser.error("--check-in-p51-upper requires --smooth-p51-upper")
        if args.p51_section_plan and (not args.p51_plm_profile or args.repair_p51_inlet
                                     or args.smooth_p51_upper or not args.p51_section_plan.is_file()):
            parser.error("--p51-section-plan requires a dedicated --p51-plm-profile run")
        if args.check_in_p51_sections is not None and not args.p51_section_plan:
            parser.error("--check-in-p51-sections requires --p51-section-plan")
        args.p51_live_revision = args.check_in_p51_inlet or args.check_in_p51_upper or args.check_in_p51_sections
        if args.p51_plm_profile and (not args.p51_plm_profile.is_file() or args.plm_startup
                                  or args.p51_copy_of or args.smoke or args.spline_toolbar
                                  or args.controlled_stall or args.components_batch):
            parser.error("--p51-plm-profile requires an existing profile and a dedicated run")
        if args.plm_startup == "configured" and (args.fixture is None or not args.fixture.is_file()):
            parser.error("A configured startup check requires an existing --fixture")
        if args.plm_startup and (args.smoke or args.controlled_stall or args.components_batch or args.spline_toolbar):
            parser.error("--plm-startup requires a dedicated run")
        if args.nearby_selection or args.image_label:
            if (args.plm_startup or args.p51_plm_profile or args.p51_copy_of or args.components_batch
                    or args.controlled_stall or args.reference_crop or args.external_intersection
                    or args.sketch_guide_priority or args.smoke or args.spline_toolbar or args.spline_creation
                    or args.property_editor or args.picker_focus or args.plane_methods or args.task_footer):
                parser.error("Use nearby selection and image label checks in a dedicated session")
        if args.sketch_guide_priority and (args.external_intersection or args.reference_crop
                                          or args.p51_copy_of or args.plm_startup or args.p51_plm_profile
                                          or args.controlled_stall or args.components_batch):
            parser.error("--sketch-guide-priority requires a dedicated disposable document")
        if args.external_intersection and any((
            args.smoke, args.controlled_stall, args.components_batch, args.reference_crop,
            args.picker_focus, args.plane_methods, args.task_footer, args.spline_toolbar, args.property_editor,
            args.spline_creation, args.p51_copy_of, args.plm_startup, args.p51_plm_profile,
        )):
            parser.error("--external-intersection requires a dedicated disposable document")
        args.routes = ROUTES
        if args.controlled_stall:
            args.routes = ()
        elif args.components_batch:
            args.routes = ("file-menu-smoke", "assembly-batch", "history-batch", "history-groups")
        elif args.reference_crop:
            args.routes = ("file-menu-smoke", "reference-crop")
        elif args.nearby_selection or args.image_label:
            args.routes = ("file-menu-smoke",)
            if args.nearby_selection:
                args.routes += ("nearby-selection",)
            if args.image_label:
                args.routes += ("image-label",)
        elif args.sketch_guide_priority:
            args.routes = ("file-menu-smoke", "sketch-guide-priority")
        elif args.smoke:
            args.routes = ("file-menu-smoke",)
        elif args.external_intersection:
            args.routes = ("file-menu-smoke", "external-intersection")
        elif args.picker_focus:
            args.routes = ("file-menu-smoke", "picker-focus")
        elif args.plane_methods:
            args.routes = ("file-menu-smoke", "plane-methods")
        elif args.task_footer:
            args.routes = ("file-menu-smoke", "task-footer")
        elif args.spline_toolbar:
            args.routes = ("file-menu-smoke", "spline-toolbar")
        elif args.property_editor:
            args.routes = ("file-menu-smoke", "property-editor")
        elif args.spline_creation:
            args.routes = ("file-menu-smoke", "spline-creation")
        elif args.p51_plm_profile:
            route = ("p51-plm-sections" if args.p51_section_plan else
                     "p51-plm-upper" if args.smooth_p51_upper else
                     "p51-plm-inlet" if args.repair_p51_inlet else "p51-plm-profile")
            args.routes = (route,)
        elif args.plm_startup:
            args.routes = ("file-menu-smoke", "launch-" + args.plm_startup) if args.p51_first_project else (
                "launch-" + args.plm_startup,)
            if args.plm_checkout_readonly:
                args.routes = ("file-menu-smoke", "launch-checkout-readonly")
            if args.plm_child_sketch:
                args.routes = ("file-menu-smoke", "launch-child-sketch")
            if args.plm_save_snapshot:
                args.routes = ("file-menu-smoke", "launch-save-snapshot")
            if args.plm_project_actions:
                args.routes = ("file-menu-smoke", "launch-project-actions")
        elif args.p51_attach:
            args.routes = ("p51-attach",)
        elif args.p51_copy_of is not None:
            if args.p51_point_roundtrip:
                args.routes = ("p51-point-roundtrip",)
            else:
                args.routes = ("p51-bspline",) if args.p51_splines else ("p51-driving-horizontal-dimension",)
        with local_run_lock(root):
            reports.mkdir(exist_ok=True)
            return run(args, reports)
    except (OSError, RuntimeError, ET.ParseError) as error:
        print(f"UI harness launcher: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
