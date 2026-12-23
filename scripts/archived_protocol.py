"""Verify source bundles from both benchmark package layouts."""

import hashlib
import json
import re


def archived_protocol_hash(archive):
    """Hash exactly one engine, using package-relative keys in either archive layout."""
    names = archive.namelist()
    roots = [p for p in ("src/kitchenrush/", "src/chowbench/") if p + "engine.py" in names]
    if len(roots) != 1:
        raise ValueError("expected a single archived simulator")
    root = roots[0]
    core = ["engine.py", "config.py", "procgen.py", "oracle.py", "tools.py"]
    core += sorted(
        name.removeprefix(root) for name in names
        if re.fullmatch(re.escape(root) + r"v2/[^/]+\.py", name)
    )
    files = {n: hashlib.sha256(archive.read(root + n)).hexdigest() for n in core}
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
