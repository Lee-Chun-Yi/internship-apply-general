"""Shared workspace paths + config for the internship-apply-general scripts.

Workspace = $INTERNSHIP_WORKSPACE if set, else the parent of this scripts/ folder
(setup copies scripts/ into <workspace>/scripts/).
"""
import os
from pathlib import Path

import yaml

WS = Path(os.environ.get("INTERNSHIP_WORKSPACE") or Path(__file__).resolve().parent.parent)
CAREER = WS / "career"
REPORTS = CAREER / "reports"
APPS = WS / "applications"
TRACKER = CAREER / "tracker.md"


def load(name: str) -> dict:
    p = CAREER / name
    return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}


def profile() -> dict:
    return load("profile.yaml")


def policy() -> dict:
    return load("policy.yaml")


def targets() -> dict:
    return load("targets.yaml")


def resumes() -> list:
    return profile().get("resumes") or []


def resume_file(rid: str) -> Path:
    for r in resumes():
        if str(r.get("id")) == str(rid):
            return (WS / r["file"]).resolve()
    raise KeyError(f"resume id {rid!r} not in profile.yaml")


def tracker_rows():
    if not TRACKER.exists():
        return []
    rows = []
    for line in TRACKER.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) == 11 and c[0] not in ("Company", "---") and not set(c[0]) <= set("-"):
            rows.append(c)
    return rows
