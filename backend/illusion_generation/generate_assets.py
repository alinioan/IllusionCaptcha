#!/usr/bin/env python3
"""Generate seeded Section 6 visual assets and a server-only manifest."""

from __future__ import annotations

import argparse
import json
import secrets
from pathlib import Path
from tempfile import NamedTemporaryFile

from _sorceress_asset_generation import CATEGORIES, build_manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("illusions/assets"), help="asset output directory")
    parser.add_argument("--manifest", type=Path, default=Path("illusions/manifest.json"), help="manifest output path")
    parser.add_argument("--categories", nargs="+", choices=CATEGORIES, help="categories to generate")
    parser.add_argument("--count", type=int, default=1, help="instances per selected category")
    parser.add_argument("--session-id", default=None, help="seed namespace (random when omitted)")
    parser.add_argument("--secret", default=None, help="hex HMAC secret (random when omitted)")
    parser.add_argument("--source-dir", type=Path, default=None,
                        help="root folder for Chromatic, CCOB, and KineticCamouflage sources")
    parser.add_argument("--allow-missing-sources", action="store_true", default=True,
                        help="skip source-backed categories when no usable source images exist (default)")
    parser.add_argument("--fail-on-missing-sources", action="store_false", dest="allow_missing_sources",
                        help="fail instead of skipping source-backed categories")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count must be positive")
    selected = args.categories or list(CATEGORIES)
    session_id = args.session_id or secrets.token_hex(16)
    secret = bytes.fromhex(args.secret) if args.secret else secrets.token_bytes(32)
    category_count = {category: args.count for category in selected}

    manifest = build_manifest(category_count, secret, session_id, args.out,
                              source_dir=args.source_dir,
                              allow_missing_sources=args.allow_missing_sources)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.manifest.parent, delete=False) as output:
        staged = Path(output.name)
        try:
            json.dump(manifest, output, indent=2)
            output.write("\n")
            output.close()
            staged.replace(args.manifest)
        finally:
            staged.unlink(missing_ok=True)
    print(json.dumps({"session_id": session_id, "manifest": str(args.manifest.resolve()),
                      "assets": sum(len(challenge["assets"]) for challenge in manifest["challenges"])}))


if __name__ == "__main__":
    main()
