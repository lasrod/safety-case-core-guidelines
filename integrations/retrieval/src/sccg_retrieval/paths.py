"""Where the catalogue and the work directory are, unless told otherwise.

The work directory holds model caches, built indexes, bundles, and raw
evaluation runs. It is never inside version control: by default it is
integrations/retrieval/.work, which .gitignore excludes, or SCCG_RETRIEVAL_HOME.
"""
from __future__ import annotations

import os
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[2]


def find_repo_root(start: Path | None = None) -> Path | None:
    """The nearest ancestor holding dist/retrieval_manifest.json."""
    here = (start or Path.cwd()).resolve()
    for candidate in [here, *here.parents, PACKAGE_ROOT, *PACKAGE_ROOT.parents]:
        if (candidate / "dist" / "retrieval_manifest.json").is_file():
            return candidate
    return None


def default_dist_dir() -> Path:
    env = os.environ.get("SCCG_DIST")
    if env:
        return Path(env)
    root = find_repo_root()
    if root is None:
        raise FileNotFoundError("cannot find an SCCG dist/ directory; pass --dist or set SCCG_DIST")
    return root / "dist"


def default_home() -> Path:
    env = os.environ.get("SCCG_RETRIEVAL_HOME")
    if env:
        return Path(env)
    return PACKAGE_ROOT / ".work"
