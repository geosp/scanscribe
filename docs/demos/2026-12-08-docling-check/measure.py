"""Measure one conversion run: wall time, cold load, warm pages/s, peak RAM and VRAM (R17).

    uv run python docs/demos/2026-12-08-docling-check/measure.py -- <command> [args...]

The command is any run that prints scanscribe's progress lines on stderr, `Processing page N...`
when page N starts: the scanscribe CLI itself, or the phase 01 prototype script.
- **Cold load:** from start to the first progress line (process start, imports, model load and
  the first render), with the weights already cached.
- **Warm rate:** all N pages divided by (wall time - cold load), so it holds when pages are
  generated in batches and their progress lines arrive in groups (plan R17, D6).
- **Peak RAM:** the largest resident set of any child process that was waited for
  (`RUSAGE_CHILDREN`): the command, its descendants that were reaped, and the nvidia-smi polls,
  which are far smaller. A descendant nobody waited for is not counted.
- **Peak VRAM:** the largest sum of GPU memory over the command's process tree, polled every
  0.2 s with nvidia-smi ("n/a" without it). Polling makes it a lower bound.
The command's stderr is passed through; its stdout is left alone. It prints only numbers. When the
command fails, the row shows its exit code and no rates, since the run did not finish.
"""

from __future__ import annotations

import os
import re
import resource
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

PROGRESS = re.compile(r"Processing page (\d+)")


def descendants(root: int) -> set[int]:
    """The pid and all its descendants, from /proc."""
    children: dict[int, list[int]] = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = (entry / "stat").read_text().rsplit(")", 1)[1].split()
        except OSError:
            continue
        children.setdefault(int(fields[1]), []).append(int(entry.name))
    tree, todo = {root}, [root]
    while todo:
        for child in children.get(todo.pop(), []):
            tree.add(child)
            todo.append(child)
    return tree


class VramPoller(threading.Thread):
    def __init__(self, pid: int) -> None:
        super().__init__(daemon=True)
        self.pid = pid
        self.peak_mib = 0
        self.available = shutil.which("nvidia-smi") is not None
        self.stop = threading.Event()

    def run(self) -> None:
        query = [
            "nvidia-smi",
            "--query-compute-apps=pid,used_memory",
            "--format=csv,noheader,nounits",
        ]
        while self.available and not self.stop.is_set():
            try:
                out = subprocess.run(query, capture_output=True, text=True, check=True).stdout
            except (OSError, subprocess.CalledProcessError):
                self.available = False
                break
            tree = descendants(self.pid)
            used = sum(
                int(mib)
                for pid, mib in (line.split(", ") for line in out.splitlines() if line)
                if int(pid) in tree
            )
            self.peak_mib = max(self.peak_mib, used)
            self.stop.wait(0.2)


def main(command: list[str]) -> int:
    start = time.monotonic()
    process = subprocess.Popen(command, stderr=subprocess.PIPE, text=True, bufsize=1)
    poller = VramPoller(process.pid)
    poller.start()
    page_times: dict[int, float] = {}
    device = "unknown"
    assert process.stderr is not None
    for line in process.stderr:
        now = time.monotonic() - start
        sys.stderr.write(line)
        if match := PROGRESS.search(line):
            page_times.setdefault(int(match.group(1)), now)
        if line.startswith("Using device:"):
            device = line.split(":", 1)[1].strip()
    code = process.wait()
    end = time.monotonic() - start
    poller.stop.set()
    poller.join()
    peak_rss_mib = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    pages = max(page_times, default=0)
    cold = page_times.get(1)
    ok = code == 0
    warm = pages / (end - cold) if ok and cold is not None and end > cold else None
    if not ok:
        cold = None
    print(f"exit code: {code}", file=sys.stderr)
    print(
        "| Device | Exit | Pages | Wall s | Cold load s | Warm pages/s | Peak RAM GiB "
        "| Peak VRAM GiB |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    vram = f"{poller.peak_mib / 1024:.2f}" if poller.available else "n/a"
    print(
        f"| {device} | {code} | {pages} | {end:.1f} | {'n/a' if cold is None else f'{cold:.1f}'} | "
        f"{'n/a' if warm is None else f'{warm:.2f}'} | {peak_rss_mib / 1024:.2f} | {vram} |"
    )
    return code


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--"]:
        args = args[1:]
    if not args:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    sys.exit(main(args))
