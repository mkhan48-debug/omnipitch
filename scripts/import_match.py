#!/usr/bin/env python3
"""Register a staged bundle with the authenticated OmniPitch import API."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("descriptor", type=Path)
    parser.add_argument("--workspace-id", default="sample-workspace")
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--staging-root", type=Path, default=Path("data/staging"))
    parser.add_argument("--token", default="dev-owner", help="development bearer subject; use OIDC token in deployment")
    parser.add_argument("--create-revision", action="store_true")
    args = parser.parse_args()

    descriptor_path = args.descriptor.resolve()
    staging_root = args.staging_root.resolve()
    try:
        asset_key = str(descriptor_path.relative_to(staging_root))
    except ValueError as exc:
        raise SystemExit("Descriptor must live below --staging-root") from exc
    descriptor = json.loads(descriptor_path.read_text(encoding="utf-8"))
    metadata = json.loads((descriptor_path.parent / descriptor["match_file"]).read_text(encoding="utf-8"))
    provider_match = descriptor["provider_match"]
    payload = {
        "provider": "skillcorner_open_data",
        "source_match_id": str(provider_match["id"]),
        "source_hash": descriptor["bundle_sha256"],
        "source_asset_key": asset_key,
        "schema_version": descriptor["schema"],
        "kickoff_utc": metadata["date_time"],
        "competition": ((metadata.get("competition_edition") or {}).get("name")),
        "home_team": metadata["home_team"]["short_name"],
        "away_team": metadata["away_team"]["short_name"],
        "pitch_length_m": 105,
        "pitch_width_m": 68,
        "attribution": descriptor["attribution"],
        "authorized": True,
        "terms_confirmed": True,
        "create_revision": args.create_revision,
    }
    body = json.dumps(payload).encode()
    request = Request(
        f"{args.api_url.rstrip('/')}/api/v1/workspaces/{args.workspace_id}/imports",
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {args.token}",
            "Idempotency-Key": f"skillcorner:{provider_match['id']}:{descriptor['bundle_sha256']}",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:  # noqa: S310 - operator-configured local API
            print(json.dumps(json.load(response), indent=2))
    except HTTPError as exc:
        raise SystemExit(f"Import registration failed ({exc.code}): {exc.read().decode()}") from exc


if __name__ == "__main__":
    main()
