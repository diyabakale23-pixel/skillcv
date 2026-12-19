"""One-off helper: copy files from a LOCAL uploads folder into the configured S3-compatible bucket.

    STORAGE_BACKEND=s3 S3_BUCKET=... S3_ENDPOINT_URL=... S3_ACCESS_KEY_ID=... S3_SECRET_ACCESS_KEY=... \
        python -m app.sync_uploads ./uploads [--dry-run]

Use it once after moving to cloud storage so files uploaded during local testing (rows already in the database) keep opening.
Copy-only: it never deletes or overwrites anything. Objects that already exist in the bucket are skipped. Safe to re-run.
"""
import sys
from pathlib import Path

from . import storage
from .config import get_settings

KINDS = ("documents", "resumes")


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    dry = "--dry-run" in argv
    if len(args) != 1 or not Path(args[0]).is_dir():
        print("Usage: python -m app.sync_uploads <local-uploads-folder> [--dry-run]")
        return 2
    cfg = get_settings()
    if cfg.storage_backend != "s3":
        print("Set STORAGE_BACKEND=s3 (and the S3_* variables) first; there is nothing to copy to otherwise.")
        return 2
    client = storage._client()
    copied = skipped = 0
    for kind in KINDS:
        for f in sorted((Path(args[0]) / kind).glob("*")) if (Path(args[0]) / kind).is_dir() else []:
            if not f.is_file():
                continue
            key = storage._key(kind, f.name)
            try:
                client.head_object(Bucket=cfg.s3_bucket, Key=key)
                skipped += 1
                print(f"skip   {key} (already in bucket)")
                continue
            except Exception as exc:  # noqa: BLE001 - 404 means "not there yet"
                if getattr(exc, "response", {}).get("Error", {}).get("Code") not in {"404", "NoSuchKey", "NotFound"}:
                    raise
            print(f"{'would copy' if dry else 'copy'} {key} ({f.stat().st_size} bytes)")
            if not dry:
                client.put_object(Bucket=cfg.s3_bucket, Key=key, Body=f.read_bytes())
            copied += 1
    print(f"Done. {'Would copy' if dry else 'Copied'} {copied}, skipped {skipped}. Nothing was deleted or overwritten.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
