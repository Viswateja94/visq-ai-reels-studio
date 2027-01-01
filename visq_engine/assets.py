from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "asset_registry.json"
REGISTRY = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
FORMATS = {
    extension
    for extensions in REGISTRY["formats"].values()
    for extension in extensions
}
TAGS = {
    tag: category
    for category, tags in REGISTRY["categories"].items()
    for tag in tags
}


def _manifest(root: Path) -> dict[str, dict[str, Any]]:
    path = root / REGISTRY["license_manifest"]["filename"]
    if not path.is_file():
        return {}
    document = json.loads(path.read_text(encoding="utf-8"))
    assets = document.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError(f"{path} must contain an 'assets' list.")
    return {
        str(item["path"]): item
        for item in assets
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }


def _digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def index_assets(root: str | Path) -> dict[str, Any]:
    """Create a local inventory. Files are hashed but never uploaded or fetched."""
    asset_root = Path(root).expanduser().resolve()
    if not asset_root.is_dir():
        raise FileNotFoundError(f"Asset folder does not exist: {asset_root}")

    manifest = _manifest(asset_root)
    records: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    for path in sorted(asset_root.rglob("*")):
        if not path.is_file() or path.name == REGISTRY["license_manifest"]["filename"]:
            continue
        extension = path.suffix.lower()
        if extension not in FORMATS:
            continue
        relative = path.relative_to(asset_root).as_posix()
        metadata = manifest.get(relative, {})
        name_tokens = set(re.findall(r"[a-z0-9]+", path.as_posix().lower()))
        matched_tags = [
            tag for tag in TAGS
            if set(re.findall(r"[a-z0-9]+", tag.lower())) <= name_tokens
        ]
        declared_tags = metadata.get("tags", [])
        if not isinstance(declared_tags, list) or not all(
            isinstance(tag, str) for tag in declared_tags
        ):
            raise ValueError(f"Tags for {relative} must be a list of strings.")
        tags = list(dict.fromkeys([*matched_tags, *declared_tags]))
        digest = _digest(path)
        license_name = metadata.get("license", "unspecified")
        category = metadata.get(
            "category",
            next((TAGS[tag] for tag in matched_tags), "uncategorized"),
        )
        records.append({
            "path": relative,
            "format": extension,
            "size_bytes": path.stat().st_size,
            "sha256": digest,
            "duplicate_of": seen.get(digest),
            "category": category,
            "tags": tags,
            "license": license_name,
            "source": metadata.get("source"),
            "attribution": metadata.get("attribution"),
            "character_id": metadata.get("character_id"),
            "explicitly_provided": True,
        })
        seen.setdefault(digest, relative)

    return {
        "schema_version": REGISTRY["schema_version"],
        "root": str(asset_root),
        "indexed_count": len(records),
        "formats": REGISTRY["formats"],
        "categories": list(REGISTRY["categories"]),
        "assets": records,
    }


def search_assets(index: dict[str, Any], query: str) -> list[dict[str, Any]]:
    terms = {term.casefold() for term in re.findall(r"[^\W_]+", query, re.UNICODE)}
    if not terms:
        return list(index["assets"])
    return [
        asset
        for asset in index["assets"]
        if terms & {
            token.casefold()
            for value in (
                asset["path"],
                asset["category"],
                *asset["tags"],
                str(asset.get("license") or ""),
            )
            for token in re.findall(r"[^\W_]+", value, re.UNICODE)
        }
    ]
