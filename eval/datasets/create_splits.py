"""Prepare reproducible dev data and *provisional* held-out candidates locally."""

import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from controlled import VENDORS, cases, render, verify_rendered
from download import verify_sources

ROOT = Path(__file__).resolve().parents[2]
SEED = "docflow-phase02-v1"
PK_AUDIT = {f"pk:PKR-{i:05d}" for i in range(1, 32)}
DEV_PER_PRIMARY = 50
GOLDEN_PER_PRIMARY = 10
PROVISIONAL_PER_PRIMARY = 50
CORD_TARGET = 30
SROIE_TARGET = 30
CONTROLLED_TARGET = 40
HOLDOUT_TARGET = 2 * PROVISIONAL_PER_PRIMARY + CORD_TARGET + SROIE_TARGET + CONTROLLED_TARGET


def rank(value: str) -> str:
    return hashlib.sha256(f"{SEED}:{value}".encode()).hexdigest()


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def fp(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class Record:
    id: str
    cohort: str
    stratum: str
    vendor: str
    font: str
    images: tuple[str, ...]
    visual: int
    text: str
    inclusive: bool = False


def visual_hash(data: bytes) -> int:
    from PIL import Image

    with Image.open(io.BytesIO(data)) as image:
        small = image.convert("L").resize((17, 8))
        pixels = list(small.get_flattened_data())
    return sum(
        (pixels[y * 17 + x] > pixels[y * 17 + x + 1]) << (y * 16 + x)
        for y in range(8)
        for x in range(16)
    )


def read_pk(directory: Path) -> list[Record]:
    with zipfile.ZipFile(directory / "archive.zip") as z:
        labels = json.loads(z.read(next(n for n in z.namelist() if n.endswith(".json"))))
        result = []
        for row in labels:
            rid = row["receipt_id"]
            image = z.read(row["image_path"].replace("\\", "/"))
            transcript = z.read(f"receipt_dataset_1000/ground_truth/{rid}.txt").decode("utf-8")
            # Pakistan's transcript is whitespace-stripped by the publisher.
            result.append(
                Record(
                    f"pk:{rid}",
                    "pk",
                    row["store_category"],
                    normalize(row["store_name"]),
                    "fixed-pk-layout",
                    (fp(image),),
                    visual_hash(image),
                    normalize(transcript),
                )
            )
        return result


def parquet_rows(path: Path, columns: list[str] | None = None):
    import pyarrow.parquet as pq

    for batch in pq.ParquetFile(path).iter_batches(batch_size=16, columns=columns):
        yield from batch.to_pylist()


def read_intl(directory: Path, train: bool) -> list[Record]:
    paths = (
        ["train-00000-of-00017.parquet"]
        if train
        else ["eval-00000-of-00002.parquet", "eval-00001-of-00002.parquet"]
    )
    result = []
    for name in paths:
        for r in parquet_rows(directory / name):
            fields = json.loads(r["fields"])
            c, p = r["image_clean"]["bytes"], r["image_photo"]["bytes"]
            result.append(
                Record(
                    f"intl:{r['id']}",
                    "intl",
                    r["locale"],
                    normalize(fields["merchant"]),
                    r["font"],
                    (fp(c), fp(p)),
                    visual_hash(c),
                    normalize(r["full_text"]),
                    bool(fields["tax_included"]),
                )
            )
    return result


def sample(records: list[Record], count: int, salt: str) -> list[Record]:
    """Deterministic round robin across source-defined categories/locales."""
    groups = defaultdict(list)
    for rec in records:
        groups[rec.stratum].append(rec)
    for group in groups.values():
        group.sort(key=lambda r: rank(salt + r.id))
    output = []
    while len(output) < count:
        before = len(output)
        for key in sorted(groups, key=lambda k: rank(salt + k)):
            if groups[key] and len(output) < count:
                output.append(groups[key].pop(0))
        if len(output) == before:
            raise ValueError("Not enough records for requested sample")
    return output


def distinct(a: list[Record], b: list[Record]) -> dict:
    """Check actual base/image/text overlap and flag likely near-duplicate receipts."""
    ids = {r.id for r in a}
    hashes = {h for r in a for h in r.images}
    # Remove whitespace for consistent Pakistani text comparison.
    texts = {re.sub(r"\s+", "", r.text) for r in a}
    a_norm = [(r, re.sub(r"\s+", "", r.text)) for r in a]
    exact, near = [], []
    for r in b:
        t = re.sub(r"\s+", "", r.text)
        if r.id in ids or hashes.intersection(r.images) or t in texts:
            exact.append(r.id)
            continue
        # Conservative screening: perceptually close images + highly similar character trigrams.
        for other, ot in a_norm:
            if (r.visual ^ other.visual).bit_count() > 5:
                continue
            if min(len(t), len(ot)) < 0.9 * max(len(t), len(ot)):
                continue
            t3 = {t[i : i + 3] for i in range(len(t) - 2)}
            o3 = {ot[i : i + 3] for i in range(len(ot) - 2)}
            if t3 and len(t3 & o3) / len(t3 | o3) >= 0.9:
                near.append(r.id)
                break
    return {"exact": sorted(set(exact)), "near": sorted(set(near))}


def plan_primary(pk: list[Record], train: list[Record], held: list[Record]) -> tuple:
    # Group Pakistan by vendor because the source shares a fixed visual template.
    # All pre-inspected vendors are development-side; no inspected document can enter holdout.
    dev_vendors = {r.vendor for r in pk if r.id in PK_AUDIT}
    pk_dev = [r for r in pk if r.vendor in dev_vendors and r.id not in PK_AUDIT]
    pk_test = [r for r in pk if r.vendor not in dev_vendors and r.id not in PK_AUDIT]

    # Separate registry seed from candidate dev by a deterministic hash before sampling dev.
    def partition(rows):
        return (
            [r for r in rows if int(rank("seed" + r.id), 16) % 4 == 0],
            [r for r in rows if int(rank("seed" + r.id), 16) % 4 != 0],
        )

    pk_seed, pk_pool = partition(pk_dev)
    intl_seed, intl_pool = partition(train)
    pk_dev_selected = sample(pk_pool, DEV_PER_PRIMARY, "dev-pk")
    intl_dev_selected = sample(intl_pool, DEV_PER_PRIMARY, "dev-intl")
    dev = pk_dev_selected + intl_dev_selected
    registry = pk_seed + intl_seed
    seed_dev = distinct(registry, dev)
    if seed_dev["exact"] or seed_dev["near"]:
        raise ValueError("Registry seed and dev overlap; do not proceed")
    # Screen entire eligible held-out pools against development, seed and prior audit cases.
    left = dev + registry + [r for r in pk if r.id in PK_AUDIT]
    pk_review = distinct(left, pk_test)
    int_review = distinct(left, held)
    excluded = set(
        pk_review["exact"] + pk_review["near"] + int_review["exact"] + int_review["near"]
    )
    provisional = sample(
        [r for r in pk_test if r.id not in excluded], PROVISIONAL_PER_PRIMARY, "test-pk"
    )
    provisional += sample(
        [r for r in held if r.id not in excluded], PROVISIONAL_PER_PRIMARY, "test-intl"
    )
    # One source base receipt -> one selected representation, always photo for intl.
    if len({r.id for r in dev + registry + provisional}) != len(dev + registry + provisional):
        raise ValueError("Overlapping base IDs")
    if distinct(left, provisional)["exact"] or distinct(left, provisional)["near"]:
        raise ValueError("Exact duplicate slipped into candidate pool")
    if {r.vendor for r in provisional if r.cohort == "pk"} & dev_vendors:
        raise ValueError("Pakistani vendor-group overlap")

    # Retain the previous Phase 02 golden subset as regression anchors.
    def expand_golden(rows, salt):
        original = sample(rows[:20], 5, salt)
        used = {r.id for r in original}
        return original + sample(
            [r for r in rows if r.id not in used], GOLDEN_PER_PRIMARY - len(original), salt
        )

    golden = expand_golden(pk_dev_selected, "golden-pk")
    golden += expand_golden(intl_dev_selected, "golden-intl")
    return (
        dev,
        registry,
        golden,
        provisional,
        {
            "registry_seed_vs_dev": {
                "exact": len(seed_dev["exact"]),
                "near": len(seed_dev["near"]),
            },
            "pakistan": {
                "exact": len(pk_review["exact"]),
                "near": len(pk_review["near"]),
                "shared_template": True,
                "dev_vendor_groups": len(dev_vendors),
                "candidate_vendor_groups": len({r.vendor for r in pk_test}),
            },
            "international": {
                "exact": len(int_review["exact"]),
                "near": len(int_review["near"]),
                "train_eval_font_overlap": sorted({r.font for r in train} & {r.font for r in held}),
            },
        },
    )


def cord_candidates(directory: Path) -> tuple[list[str], dict]:
    # Privacy flag on released OCR labels is only a triage signal, not clearance.
    # No images/labels are emitted, and no candidates are opened for tuning.
    from PIL import Image

    ids, flags, seen = [], 0, set()
    path = directory / "test-00000-of-00001-9c204eb3f4e11791.parquet"
    for index, row in enumerate(parquet_rows(path)):
        raw = row["image"]["bytes"]
        digest = fp(raw)
        if digest in seen:
            continue
        seen.add(digest)
        with Image.open(io.BytesIO(raw)) as image:
            image.verify()
        gt = json.loads(row["ground_truth"])

        # Search text values rather than geometry, which contains many long numbers.
        def strings(node):
            if isinstance(node, str):
                yield node
            elif isinstance(node, list):
                for x in node:
                    yield from strings(x)
            elif isinstance(node, dict):
                for x in node.values():
                    yield from strings(x)

        text = " ".join(strings(gt))
        if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?<!\d)\d{10,}(?!\d)", text):
            flags += 1
            continue
        ids.append(f"cord:test:{index:03d}")
    selected = sorted(ids, key=rank)[:CORD_TARGET]
    if len(selected) != CORD_TARGET:
        raise ValueError("Insufficient CORD candidates")
    return selected, {
        "unique_images": len(seen),
        "text_privacy_flags": flags,
        "manual_image_privacy_review": "pending; external use blocked",
    }


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def prepare(source: Path) -> None:
    split = ROOT / "data/splits"
    # Never overwrite a frozen test manifest.
    if (split / "test_ids.txt").read_text(encoding="utf-8").strip():
        raise ValueError("Test manifest already frozen; refusing to prepare")
    sources = verify_sources(source)
    pk, train, held = read_pk(source), read_intl(source, True), read_intl(source, False)
    dev, seed, golden, provisional, leakage = plan_primary(pk, train, held)
    cord, cord_audit = cord_candidates(source)
    all_cases = cases()
    controlled_dev = [c for c in all_cases if c["partition"] == "dev"]
    controlled_held = [c for c in all_cases if c["partition"] == "holdout"]
    if len(controlled_held) != CONTROLLED_TARGET:
        raise ValueError("Controlled fixture count differs from the approved plan")
    registry = {r.vendor for r in seed} | {normalize(v) for v in VENDORS}
    coverage = {}
    for cohort in ("pk", "intl"):
        records = [r for r in dev if r.cohort == cohort]
        labeled = [r for r in records if r.vendor]
        matches = sum(r.vendor in registry for r in labeled)
        coverage[cohort] = {
            "known": matches,
            "labeled": len(labeled),
            "unknown": len(labeled) - matches,
            "reference_coverage": matches / len(labeled) if labeled else None,
            "tax_inclusive": sum(r.inclusive for r in records),
            "category_or_locale": dict(Counter(r.stratum for r in records)),
        }
    private = ROOT / "data/prepared"
    private.mkdir(parents=True, exist_ok=True)
    # No raw documents or ground truth in tracked manifests. All candidate IDs/fixtures private.
    for name, records in (("dev", dev), ("golden", golden)):
        (split / f"{name}_ids.txt").write_text(
            "".join(r.id + "\n" for r in records), encoding="utf-8"
        )
    with (split / "vendor_master.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["vendor_id", "normalized_name", "provenance"])
        for name in sorted(registry):
            writer.writerow(
                [
                    f"vendor-{rank(name)[:16]}",
                    name,
                    "fictional"
                    if name in {normalize(v) for v in VENDORS}
                    else "independent_synthetic_seed",
                ]
            )
    render(controlled_dev, private / "controlled_dev")
    render(controlled_held, private / "controlled_holdout")
    dev_hashes, dev_checks = verify_rendered(controlled_dev, private / "controlled_dev")
    held_hashes, held_checks = verify_rendered(controlled_held, private / "controlled_holdout")
    if dev_hashes & held_hashes:
        raise ValueError("Controlled development and holdout image overlap")
    write_json(private / "controlled_dev_reference.json", controlled_dev)
    write_json(private / "controlled_holdout_reference.json", controlled_held)
    write_json(
        private / "candidate_manifest.json",
        {
            "status": "provisional_not_frozen",
            "primary": [
                {"id": r.id, "representation": "photo" if r.cohort == "intl" else "original"}
                for r in provisional
            ],
            "cord_candidates": cord,
            "sroie": {"status": "quarantined", "target": SROIE_TARGET, "ids": []},
            "controlled": [c["id"] for c in controlled_held],
            "target_total": HOLDOUT_TARGET,
            "budget_gate": "No paid run or freeze until owner-approved cost and source preflight",
        },
    )
    write_json(
        private / "dev_manifest.json",
        {
            "primary_dev": [
                {"id": r.id, "representation": "photo" if r.cohort == "intl" else "original"}
                for r in dev
            ],
            "registry_seed_ids": [r.id for r in seed],
            "audit_only_ids": sorted(PK_AUDIT),
            "controlled_dev_ids": [c["id"] for c in controlled_dev],
        },
    )
    results = ROOT / "eval/results"
    results.mkdir(parents=True, exist_ok=True)
    write_json(
        results / "phase02_audit.json",
        {
            "status": "prepared_dev; holdout_not_frozen",
            "sources": sources,
            "source_base_counts": {
                "pk": len(pk),
                "intl_train": len(train),
                "intl_eval": len(held),
                "cord": cord_audit["unique_images"],
                "sroie": "quarantined",
            },
            "dev": len(dev),
            "golden": len(golden),
            "seed_records": len(seed),
            "registry_names": len(registry),
            "dev_reference_vendor_coverage": coverage,
            "leakage": leakage,
            "cord": cord_audit,
            "provisional_primary": len(provisional),
            "provisional_cord": len(cord),
            "controlled_dev": len(controlled_dev),
            "controlled_holdout": len(controlled_held),
            "controlled_integrity": {
                "dev": dev_checks,
                "holdout": held_checks,
                "exact_cross_split_overlap": 0,
            },
            "controlled_expected_positive": sum(
                c["expected_route"] == "auto_approve" for c in controlled_held
            ),
            "holdout_target": HOLDOUT_TARGET,
            "sroie_target": SROIE_TARGET,
            "maximum_paid_calls_if_full_comparison": HOLDOUT_TARGET * 5,
            "sroie": "owner-approved quarantine; no heldout selection",
            "frozen_test": False,
            "paid_calls": 0,
        },
    )
    print("Preparation complete; local aggregate report: eval/results/phase02_audit.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    prepare(parser.parse_args().source_dir)
