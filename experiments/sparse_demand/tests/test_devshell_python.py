#!/usr/bin/env python3
"""The repository dev shell provides a Nix-store Python with NumPy and SciPy."""

import json
import subprocess
import sys
from pathlib import Path


PROBE = (
    "import json, sys, numpy, scipy; "
    "print(json.dumps({"
    "'sys.executable': sys.executable, "
    "'numpy.__file__': numpy.__file__, "
    "'scipy.__file__': scipy.__file__, "
    "'numpy.__version__': numpy.__version__, "
    "'scipy.__version__': scipy.__version__"
    "}))"
)

REQUIRED_FIELDS = (
    "sys.executable",
    "numpy.__file__",
    "scipy.__file__",
    "numpy.__version__",
    "scipy.__version__",
)


def parse_payload(stdout):
    """Parse the JSON object printed by the probe, ignoring shell hook banners."""
    text = stdout.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        for line in reversed(text.splitlines()):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                return value
        raise


def main():
    repo_root = Path(__file__).resolve().parents[3]
    command = [
        "nix",
        "develop",
        str(repo_root),
        "-i",
        "-k",
        "HOME",
        "-c",
        "python",
        "-c",
        PROBE,
    ]
    proc = subprocess.run(
        command,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    try:
        assert proc.returncode == 0, (
            f"dev shell python probe exited with {proc.returncode}"
        )
        payload = parse_payload(proc.stdout)
        assert isinstance(payload, dict), "probe stdout is not a JSON object"
        for field in REQUIRED_FIELDS:
            assert field in payload, f"missing probe field {field!r}"
            assert isinstance(payload[field], str), (
                f"probe field {field!r} is not a string"
            )
        executable = payload["sys.executable"]
        assert executable.startswith("/nix/store/"), (
            f"sys.executable {executable!r} is not under /nix/store/"
        )
        assert executable != "/usr/bin/python3", (
            "dev shell fell back to host /usr/bin/python3"
        )
        for field in ("numpy.__file__", "scipy.__file__"):
            path = payload[field]
            assert path.startswith("/nix/store/"), (
                f"{field} {path!r} is not under /nix/store/"
            )
        for field in ("numpy.__version__", "scipy.__version__"):
            assert payload[field].strip() != "", (
                f"{field} is empty"
            )
    except AssertionError as exc:
        sys.stderr.write(
            f"FAIL: {exc}\n"
            f"command: {command}\n"
            f"returncode: {proc.returncode}\n"
            f"stdout:\n{proc.stdout}\n"
            f"stderr:\n{proc.stderr}\n"
        )
        raise
    print(
        f"ok: dev shell python {executable}, "
        f"numpy {payload['numpy.__version__']}, "
        f"scipy {payload['scipy.__version__']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
