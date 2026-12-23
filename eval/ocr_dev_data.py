"""Read only the pinned Phase 02 development cohort, never held-out images."""

import hashlib
import io
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class Sample:
    id: str
    cohort: str
    stratum: str
    image: bytes
    transcript: str
    fields: dict
    quality: str = "presumed_readable"


def load_dev(root: Path = ROOT) -> list[Sample]:
    from PIL import Image
    from pyarrow import parquet as pq

    raw = root / "data/raw"
    prepared = root / "data/prepared"
    split = root / "data/splits"
    manifest = json.loads((prepared / "dev_manifest.json").read_text(encoding="utf-8"))
    ids = set((split / "dev_ids.txt").read_text().splitlines())
    assert ids == {r["id"] for r in manifest["primary_dev"]}
    assert len(ids) == 100
    assert not ids.intersection((split / "test_ids.txt").read_text().splitlines())
    from eval.datasets.download import SOURCES

    for name in ("archive.zip", "train-00000-of-00017.parquet"):
        with (raw / name).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != SOURCES[name]:
                raise ValueError(f"Source fingerprint mismatch: {name}")
    samples = []
    with zipfile.ZipFile(raw / "archive.zip") as archive:
        label = next(n for n in archive.namelist() if n.endswith(".json"))
        for row in json.loads(archive.read(label)):
            rid = "pk:" + row["receipt_id"]
            if rid not in ids:
                continue
            transcript = archive.read(
                f"receipt_dataset_1000/ground_truth/{row['receipt_id']}.txt"
            ).decode("utf-8")
            samples.append(
                Sample(
                    rid,
                    "pk",
                    row["store_category"],
                    archive.read(row["image_path"].replace("\\", "/")),
                    transcript,
                    {
                        "vendor": row["store_name"],
                        "date": row["date"],
                        "currency": "PKR",
                        "total": row["total"],
                        "subtotal": row["subtotal"],
                        "tax": row["tax"],
                    },
                )
            )
    columns = ["id", "locale", "fields", "image_photo", "full_text"]
    train = pq.ParquetFile(raw / "train-00000-of-00017.parquet")
    for batch in train.iter_batches(batch_size=16, columns=columns):
        for row in batch.to_pylist():
            rid = "intl:" + row["id"]
            if rid not in ids:
                continue
            fields = json.loads(row["fields"])
            samples.append(
                Sample(
                    rid,
                    "intl",
                    row["locale"],
                    row["image_photo"]["bytes"],
                    row["full_text"],
                    {
                        "vendor": fields["merchant"],
                        "date": fields["date"],
                        "currency": fields["currency"],
                        "total": fields["total"],
                        "subtotal": fields["subtotal"],
                    },
                )
            )
    assert len(samples) == 100 and {s.id for s in samples} == ids
    assert sum(s.cohort == "pk" for s in samples) == 50
    assert all(
        r["representation"] == ("original" if r["id"].startswith("pk:") else "photo")
        for r in manifest["primary_dev"]
    ), "Unexpected representation; check manifest"
    controlled = json.loads(
        (prepared / "controlled_dev_reference.json").read_text(encoding="utf-8")
    )
    assert {r["id"] for r in controlled} == set(manifest["controlled_dev_ids"])
    for row in controlled:
        fields = row["reference"] or {}
        samples.append(
            Sample(
                row["id"],
                "controlled",
                row["scenario"],
                (prepared / "controlled_dev" / (row["id"].replace(":", "_") + ".png")).read_bytes(),
                row["text"] or "",
                {
                    "vendor": fields.get("vendor_name"),
                    "date": fields.get("document_date"),
                    "currency": fields.get("currency"),
                    "total": fields.get("total"),
                    "subtotal": fields.get("subtotal"),
                    "tax": fields.get("tax"),
                },
                row["quality"],
            )
        )
    assert len(samples) == 116 and len({s.id for s in samples}) == 116
    for sample in samples:
        with Image.open(io.BytesIO(sample.image)) as image:
            image.verify()
    return sorted(samples, key=lambda s: s.id)
