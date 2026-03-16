from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable

import boto3  # type: ignore[import-not-found]

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATHS = [PROJECT_ROOT / "data" / "raw", PROJECT_ROOT / "data" / "quality"]


def iter_files(paths: Iterable[Path]) -> Iterable[Path]:
    for path in paths:
        if not path.exists():
            continue
        if path.is_file():
            yield path
            continue
        for file_path in path.rglob("*"):
            if file_path.is_file():
                yield file_path


def build_key(file_path: Path, base_prefix: str, root: Path) -> str:
    rel = file_path.relative_to(root).as_posix()
    prefix = base_prefix.strip("/")
    return f"{prefix}/{rel}"


def main() -> None:
    if load_dotenv:
        load_dotenv()

    account_id = os.getenv("R2_ACCOUNT_ID", "").strip()
    access_key = os.getenv("R2_ACCESS_KEY_ID", "").strip()
    secret_key = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
    bucket = os.getenv("R2_BUCKET", "").strip()
    endpoint = os.getenv("R2_ENDPOINT", "").strip()
    prefix = os.getenv("R2_PREFIX", "crypto").strip()

    if not all([account_id, access_key, secret_key, bucket, endpoint]):
        raise RuntimeError("Missing R2 credentials in .env")

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="auto",
    )

    root = PROJECT_ROOT
    files = list(iter_files(DEFAULT_PATHS))
    if not files:
        print("No files found to upload.")
        return

    for file_path in files:
        key = build_key(file_path, prefix, root)
        client.upload_file(str(file_path), bucket, key)
        print(f"Uploaded: {file_path} -> s3://{bucket}/{key}")


if __name__ == "__main__":
    main()
