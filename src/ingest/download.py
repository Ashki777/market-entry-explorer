"""Download the raw open-data files listed in config/sources.yaml into data/raw/.

Usage (from the project root):
    python -m src.ingest.download            # everything, skipping files already there
    python -m src.ingest.download --only dvf_2024
    python -m src.ingest.download --latest   # ignore pinned URLs, ask data.gouv.fr for the newest
    python -m src.ingest.download --force    # download again even if the file exists

Each download is recorded in data/raw/manifest.json (URL, size, SHA-256, date),
so you can always say exactly which release your numbers come from.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "sources.yaml"
RAW_DIR = ROOT / "data" / "raw"
MANIFEST_PATH = RAW_DIR / "manifest.json"
DATAGOUV_API = "https://www.data.gouv.fr/api/1/datasets/{dataset_id}/"
CHUNK = 1024 * 1024  # 1 MB


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def pick_resource(resources: list[dict[str, Any]], title_pattern: str) -> dict[str, Any]:
    """Return the single resource whose title matches the regex. Fail loudly otherwise."""
    regex = re.compile(title_pattern, re.IGNORECASE)
    matches = [r for r in resources if regex.search(r.get("title", ""))]
    if len(matches) != 1:
        titles = "\n  ".join(r.get("title", "?") for r in resources)
        raise ValueError(
            f"Pattern {title_pattern!r} matched {len(matches)} resources, expected 1.\nAvailable titles:\n  {titles}"
        )
    return matches[0]


def resolve_latest(source: dict[str, Any]) -> tuple[str, str]:
    """Ask the data.gouv.fr API for the current URL of a resource. Returns (url, title)."""
    url = DATAGOUV_API.format(dataset_id=source["dataset_id"])
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    resource = pick_resource(resp.json()["resources"], source["title_pattern"])
    return resource["url"], resource["title"]


def url_exists(url: str) -> bool:
    try:
        resp = requests.head(url, allow_redirects=True, timeout=30)
        return resp.status_code == 200
    except requests.RequestException:
        return False


def download_file(url: str, dest: Path) -> None:
    """Stream a file to disk with a simple progress display. Writes to .part first."""
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("Content-Length", 0))
        done = 0
        with open(tmp, "wb") as f:
            for chunk in resp.iter_content(chunk_size=CHUNK):
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = done / total * 100
                    print(f"\r    {done / 1e6:,.0f} / {total / 1e6:,.0f} MB ({pct:.0f}%)", end="")
                else:
                    print(f"\r    {done / 1e6:,.0f} MB", end="")
    print()
    tmp.replace(dest)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def load_manifest() -> dict[str, Any]:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def save_manifest(manifest: dict[str, Any]) -> None:
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


def fetch_source(name: str, source: dict[str, Any], latest: bool, force: bool) -> dict | None:
    dest = RAW_DIR / source["file"]

    if dest.exists() and not force:
        print(f"[skip] {name}: already in data/raw/{source['file']}")
        return None

    if source["kind"] == "url":
        url, title = source["pinned_url"], "pinned"
    elif latest:
        url, title = resolve_latest(source)
    elif url_exists(source["pinned_url"]):
        url, title = source["pinned_url"], "pinned"
    else:
        print(f"[warn] {name}: pinned URL no longer works, using the newest release instead")
        url, title = resolve_latest(source)

    size = source.get("approx_size_mb")
    print(f"[get] {name} ({size} MB)" if size else f"[get] {name}")
    download_file(url, dest)
    return {
        "file": source["file"],
        "url": url,
        "resource_title": title,
        "bytes": dest.stat().st_size,
        "sha256": sha256(dest),
        "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="download a single source, by its name in sources.yaml")
    parser.add_argument("--latest", action="store_true", help="ignore pinned URLs")
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    args = parser.parse_args(argv)

    config = load_config()
    sources = config["sources"]
    if args.only:
        if args.only not in sources:
            print(f"Unknown source {args.only!r}. Choices: {', '.join(sources)}")
            return 1
        sources = {args.only: sources[args.only]}

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()
    for name, source in sources.items():
        entry = fetch_source(name, source, latest=args.latest, force=args.force)
        if entry:
            manifest[name] = entry
            save_manifest(manifest)
    print("Done. Downloads are recorded in data/raw/manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
