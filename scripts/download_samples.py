#!/usr/bin/env python3
"""Download one authorized SkillCorner Open Data match into private staging."""

from __future__ import annotations

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

REPOSITORY = "https://raw.githubusercontent.com/SkillCorner/opendata/master"
MEDIA = "https://media.githubusercontent.com/media/SkillCorner/opendata/master"
MANIFEST_URL = f"{REPOSITORY}/data/matches.json"
MAX_ASSET_BYTES = 2 * 1024 * 1024 * 1024


def download(url: str, destination: Path, max_bytes: int = MAX_ASSET_BYTES) -> str:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = Request(url, headers={"User-Agent": "OmniPitch-sample-import/0.4"})
    digest = sha256()
    total = 0
    with urlopen(request, timeout=60) as response:  # noqa: S310 - fixed, allowlisted provider URLs
        declared = response.headers.get("Content-Length")
        if declared and int(declared) > max_bytes:
            raise RuntimeError(f"provider asset exceeds configured limit: {url}")
        with NamedTemporaryFile("wb", dir=destination.parent, delete=False) as temporary:
            while chunk := response.read(1024 * 1024):
                total += len(chunk)
                if total > max_bytes:
                    raise RuntimeError(f"provider asset exceeded configured limit while streaming: {url}")
                digest.update(chunk)
                temporary.write(chunk)
            temporary.flush()
            os.fsync(temporary.fileno())
            temp_path = Path(temporary.name)
    os.replace(temp_path, destination)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--match-id", required=True, type=int)
    parser.add_argument("--staging-root", type=Path, default=Path("data/staging"))
    parser.add_argument("--accept-attribution", action="store_true", help="confirm you will preserve SkillCorner attribution")
    args = parser.parse_args()
    if not args.accept_attribution:
        raise SystemExit("Refusing download: rerun with --accept-attribution after reviewing ATTRIBUTION.md")

    with urlopen(Request(MANIFEST_URL, headers={"User-Agent": "OmniPitch-sample-import/0.4"}), timeout=30) as response:  # noqa: S310
        manifest = json.load(response)
    selected = next((row for row in manifest if int(row["id"]) == args.match_id), None)
    if not selected:
        available = ", ".join(str(row["id"]) for row in manifest)
        raise SystemExit(f"Match {args.match_id} is not in the current provider manifest. Available: {available}")

    destination = (args.staging_root / "skillcorner" / str(args.match_id)).resolve()
    base = f"data/matches/{args.match_id}"
    assets = {
        f"{args.match_id}_match.json": f"{REPOSITORY}/{base}/{args.match_id}_match.json",
        f"{args.match_id}_dynamic_events.csv": f"{REPOSITORY}/{base}/{args.match_id}_dynamic_events.csv",
        f"{args.match_id}_tracking_extrapolated.jsonl": f"{MEDIA}/{base}/{args.match_id}_tracking_extrapolated.jsonl",
    }
    hashes = {name: download(url, destination / name) for name, url in assets.items()}
    bundle_hash = sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    descriptor = {
        "schema": "skillcorner-open-bundle-v1",
        "provider_manifest_url": MANIFEST_URL,
        "provider_match": selected,
        "match_file": f"{args.match_id}_match.json",
        "tracking_file": f"{args.match_id}_tracking_extrapolated.jsonl",
        "events_file": f"{args.match_id}_dynamic_events.csv",
        "files": hashes,
        "bundle_sha256": bundle_hash,
        "attribution": "SkillCorner Open Data — https://github.com/SkillCorner/opendata",
    }
    descriptor_path = destination / "bundle.json"
    with NamedTemporaryFile("w", encoding="utf-8", dir=destination, delete=False) as temporary:
        json.dump(descriptor, temporary, indent=2, sort_keys=True)
        temporary.write("\n")
        temporary.flush()
        os.fsync(temporary.fileno())
        temp_path = Path(temporary.name)
    os.replace(temp_path, descriptor_path)
    print(json.dumps({"descriptor": str(descriptor_path), "bundle_sha256": bundle_hash, "asset_count": len(hashes)}, indent=2))


if __name__ == "__main__":
    main()
