#!/usr/bin/env python3
"""Invalid CLI usage and bad output paths exit 2 without running the driver."""

import subprocess
import sys
import tempfile
from pathlib import Path


def run_command(command, cwd):
    return subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
    )


def describe(command, proc):
    return (
        f"command: {command}\n"
        f"returncode: {proc.returncode}\n"
        f"stdout:\n{proc.stdout.decode('utf-8', 'replace')}\n"
        f"stderr:\n{proc.stderr.decode('utf-8', 'replace')}\n"
    )


def assert_exit_two(label, command, proc, cwd):
    assert proc.returncode == 2, (
        f"{label} exited with {proc.returncode}, expected 2\n"
        f"{describe(command, proc)}"
    )
    assert proc.stderr.strip() != b"", (
        f"{label} wrote no stderr\n{describe(command, proc)}"
    )


def main():
    repo_root = Path(__file__).resolve().parents[3]
    driver = repo_root / "experiments" / "sparse_demand" / "driver.py"
    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        out_dir = root / "out"
        out_dir.mkdir()
        report_path = out_dir / "report.json"
        report_text_path = out_dir / "report.txt"
        failure_path = out_dir / "fail.json"
        output_paths = (report_path, report_text_path, failure_path)

        invalid_commands = (
            (
                "unknown option",
                [
                    sys.executable,
                    str(driver),
                    "--no-such-flag",
                    "--json",
                    str(report_path),
                    "--report",
                    str(report_text_path),
                    "--failure-report",
                    str(failure_path),
                ],
            ),
            (
                "invalid wrong-certificate choice",
                [
                    sys.executable,
                    str(driver),
                    "--inject-wrong-certificate",
                    "bogus",
                    "--json",
                    str(report_path),
                    "--report",
                    str(report_text_path),
                    "--failure-report",
                    str(failure_path),
                ],
            ),
            (
                "invalid failure injection choice",
                [
                    sys.executable,
                    str(driver),
                    "--inject-failure",
                    "bogus",
                    "--json",
                    str(report_path),
                    "--report",
                    str(report_text_path),
                    "--failure-report",
                    str(failure_path),
                ],
            ),
            (
                "both injection options",
                [
                    sys.executable,
                    str(driver),
                    "--inject-wrong-certificate",
                    "primal_feasibility",
                    "--inject-failure",
                    "objective",
                    "--json",
                    str(report_path),
                    "--report",
                    str(report_text_path),
                    "--failure-report",
                    str(failure_path),
                ],
            ),
            (
                "both injection options with none",
                [
                    sys.executable,
                    str(driver),
                    "--inject-wrong-certificate",
                    "none",
                    "--inject-failure",
                    "none",
                    "--json",
                    str(report_path),
                    "--report",
                    str(report_text_path),
                    "--failure-report",
                    str(failure_path),
                ],
            ),
        )
        for label, command in invalid_commands:
            proc = run_command(command, root)
            assert_exit_two(label, command, proc, root)
            for path in output_paths:
                assert not path.exists(), (
                    f"{label} wrote output path {path}\n"
                    f"{describe(command, proc)}"
                )

        path_options = ("--json", "--report", "--failure-report")
        for index, option in enumerate(path_options):
            case_dir = out_dir / f"missing_{index}"
            case_dir.mkdir()
            valid_paths = {
                "--json": case_dir / "report.json",
                "--report": case_dir / "report.txt",
                "--failure-report": case_dir / "fail.json",
            }
            missing_path = root / f"missing_parent_{index}" / "output.dat"
            paths = dict(valid_paths)
            paths[option] = missing_path
            command = [
                sys.executable,
                str(driver),
                "--check",
                "--inject-wrong-certificate",
                "duality_gap",
                "--json",
                str(paths["--json"]),
                "--report",
                str(paths["--report"]),
                "--failure-report",
                str(paths["--failure-report"]),
            ]
            proc = run_command(command, root)
            label = f"missing {option} parent"
            assert_exit_two(label, command, proc, root)
            for path in paths.values():
                assert not path.exists(), (
                    f"{label} wrote output path {path} before rejecting "
                    f"the missing parent\n"
                    f"{describe(command, proc)}"
                )

        for index, option in enumerate(path_options):
            case_dir = out_dir / f"directory_{index}"
            case_dir.mkdir()
            dir_target = case_dir / "existing_directory"
            dir_target.mkdir()
            valid_paths = {
                "--json": case_dir / "report.json",
                "--report": case_dir / "report.txt",
                "--failure-report": case_dir / "fail.json",
            }
            paths = dict(valid_paths)
            paths[option] = dir_target
            command = [
                sys.executable,
                str(driver),
                "--json",
                str(paths["--json"]),
                "--report",
                str(paths["--report"]),
                "--failure-report",
                str(paths["--failure-report"]),
            ]
            proc = run_command(command, root)
            label = f"directory {option}"
            assert_exit_two(label, command, proc, root)
            for other_option in path_options:
                if other_option == option:
                    continue
                other_path = paths[other_option]
                assert not other_path.exists(), (
                    f"{label} wrote valid output path {other_path} before "
                    f"rejecting the directory path\n"
                    f"{describe(command, proc)}"
                )
            assert dir_target.is_dir(), (
                f"{label} changed the existing directory {dir_target}"
            )
    print(
        "ok: invalid CLI usage and bad output paths exited 2 without output"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
