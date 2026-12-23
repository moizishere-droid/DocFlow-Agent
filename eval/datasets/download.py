"""Verify the manually downloaded, pinned source files; no network or extraction."""

import argparse
import hashlib
from pathlib import Path

# Local fingerprints captured during the initial complete file audit.
SOURCES = {
    "archive.zip": "36292177ffff03a35bc151e3b7d2af1d35d209cd86fd8dee269d095c9014a479",
    "train-00000-of-00017.parquet": "7890a1c87b639e9969a799e83c0891d4c6d5cc202e466c9edb57972144287d54",
    "eval-00000-of-00002.parquet": "f18570249bbb827b0c7c80887daab1caaa64ec03e676e6f640944dbcdd40ba66",
    "eval-00001-of-00002.parquet": "5b2194caf55a21d6e42cdb6021dd0836fc0cc5ce220d1798bd168394e941ee48",
    "test-00000-of-00001-9c204eb3f4e11791.parquet": "51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7",
    "test-00000-of-00001.parquet": "04f8f31b45944cc6e6459a7a95c851a721fc93ffec0a5c29ece9ded734a684c2",
}


def verify_sources(directory: Path) -> dict[str, dict]:
    result = {}
    for name, expected in SOURCES.items():
        path = directory / name
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"Source fingerprint mismatch: {name}")
        result[name] = {"sha256": actual, "bytes": path.stat().st_size}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    args = parser.parse_args()
    for filename in verify_sources(args.source_dir):
        print(f"Verified {filename}")
