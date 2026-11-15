"""Pinned real Skill sources used by the EigenSkill causal smoke experiment."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE_DIR = ROOT / "sources"
MANIFEST_PATH = SOURCE_DIR / "manifest.json"


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))


def load_skill(skill_id: str) -> str:
    entry = next(item for item in load_manifest()["sources"] if item["id"] == skill_id)
    return (ROOT / entry["file"]).read_text(encoding="utf-8")


def skill_files() -> dict[str, Path]:
    return {item["id"]: ROOT / item["file"] for item in load_manifest()["sources"]}
