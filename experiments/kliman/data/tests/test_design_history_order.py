"""DESIGN.md is committed alone first and precedes every other experiments/kliman file."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[4]
DESIGN_PATH = "experiments/kliman/DESIGN.md"
PATH_PREFIX = "experiments/kliman/"


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def git_text(*args: str) -> str:
    result = git(*args)
    assert result.returncode == 0, f"git {' '.join(args)} failed: {result.stderr.strip()}"
    return result.stdout


def is_ancestor(ancestor: str, descendant: str) -> bool:
    result = git("merge-base", "--is-ancestor", ancestor, descendant)
    return result.returncode == 0


def parse_added_commits(output: str) -> list[tuple[str, list[str]]]:
    commits: list[tuple[str, list[str]]] = []
    current: str | None = None
    current_paths: list[str] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("COMMIT:"):
            if current is not None:
                commits.append((current, current_paths))
            current = line[len("COMMIT:"):]
            current_paths = []
        elif current is not None:
            current_paths.append(line)
    if current is not None:
        commits.append((current, current_paths))
    return commits


def main() -> int:
    assert git_text("rev-parse", "--is-inside-work-tree").strip() == "true", "repository must be a git work tree"

    added_output = git_text(
        "log",
        "--reverse",
        "--diff-filter=A",
        "--name-only",
        "--format=COMMIT:%H",
        "--",
        "experiments/kliman",
    )
    added_commits = parse_added_commits(added_output)
    assert added_commits, "no commit adds any file under experiments/kliman"

    design_commits = [commit for commit, paths in added_commits if DESIGN_PATH in paths]
    assert design_commits, "no commit adds experiments/kliman/DESIGN.md"
    design_commit = design_commits[0]

    # The first commit touching experiments/kliman adds only DESIGN.md, and the
    # tree at that commit holds only DESIGN.md there.
    first_commit, first_paths = added_commits[0]
    assert first_commit == design_commit, (
        "the first commit adding files under experiments/kliman must add DESIGN.md, "
        f"but {first_commit} added {first_paths}"
    )
    assert first_paths == [DESIGN_PATH], (
        f"first commit under experiments/kliman must add only {DESIGN_PATH}, got {first_paths}"
    )
    tree_paths = [
        line
        for line in git_text(
            "ls-tree", "-r", "--name-only", design_commit, "--", "experiments/kliman"
        ).splitlines()
        if line.strip()
    ]
    assert tree_paths == [DESIGN_PATH], (
        f"tree at design commit must contain only {DESIGN_PATH} under experiments/kliman, got {tree_paths}"
    )

    # DESIGN.md's add commit precedes every other file added under
    # experiments/kliman (including data/ and any later code/result).
    earliest_add: dict[str, str] = {}
    for commit, paths in added_commits:
        for path in paths:
            if not path.startswith(PATH_PREFIX) or path == DESIGN_PATH:
                continue
            earliest_add.setdefault(path, commit)
    for path, add_commit in earliest_add.items():
        assert add_commit != design_commit, (
            f"{path} was added in the same commit as DESIGN.md ({design_commit})"
        )
        assert is_ancestor(design_commit, add_commit), (
            f"DESIGN.md commit {design_commit} does not precede {path} add commit {add_commit}"
        )

    # Every commit touching experiments/kliman other than the design commit
    # must descend from the design commit.
    touching = [
        line.strip()
        for line in git_text("log", "--format=%H", "--", "experiments/kliman").splitlines()
        if line.strip()
    ]
    assert design_commit in touching, "DESIGN.md commit must touch experiments/kliman"
    for commit in touching:
        if commit == design_commit:
            continue
        assert is_ancestor(design_commit, commit), (
            f"commit {commit} touches experiments/kliman but is not a descendant of the DESIGN.md commit {design_commit}"
        )

    print(
        "ok: first commit under experiments/kliman adds only DESIGN.md and precedes "
        "every other experiments/kliman file"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
