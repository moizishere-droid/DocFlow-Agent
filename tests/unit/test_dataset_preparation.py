"""Phase 02 deterministic checks; no raw dataset or network needed."""

from decimal import Decimal
from pathlib import Path

import pytest

DATASETS = Path(__file__).resolve().parents[2] / "eval/datasets"


@pytest.fixture
def modules(monkeypatch):
    monkeypatch.syspath_prepend(str(DATASETS))
    import controlled
    import create_splits

    return controlled, create_splits


def test_controlled_contract(modules):
    controlled, _ = modules
    cases = controlled.cases()
    dev = [c for c in cases if c["partition"] == "dev"]
    held = [c for c in cases if c["partition"] == "holdout"]
    assert len(dev) == 16 and len(held) == 40
    assert len({c["id"] for c in cases}) == 56
    clean = [c for c in held if c["expected_route"] == "auto_approve"]
    assert len(clean) == 16
    assert {c["reference"]["currency"] for c in clean} == set(controlled.CURRENCIES)
    for c in clean:
        r = c["reference"]
        assert Decimal(r["subtotal"]) + Decimal(r["tax"]) == Decimal(r["total"])
        assert r["currency"] in c["text"]
        assert r["vendor_name"] in controlled.VENDORS
        assert (
            -Decimal(r["total"]).as_tuple().exponent == controlled.CURRENCY_PRECISION[r["currency"]]
        )
    assert all(c["forbid_auto_approval"] for c in held if c not in clean)
    assert any(c["format"] == "pdf" for c in held)
    assert any(c["document_type"] == "invoice" for c in held)
    assert (
        next(c for c in held if c["scenario"] == "unreadable")["expected_route"]
        == "reject_unreadable"
    )


def test_missing_fields_are_not_invented(modules):
    controlled, _ = modules
    by_scenario = {c["scenario"]: c for c in controlled.cases() if c["partition"] == "holdout"}
    assert by_scenario["missing_date"]["reference"]["document_date"] is None
    assert by_scenario["missing_tax"]["reference"]["tax"] is None
    assert by_scenario["ambiguous_currency"]["reference"]["currency"] is None
    assert by_scenario["tax_inclusive"]["reference"]["subtotal"] is None
    assert by_scenario["duplicate"]["duplicate_history"]
    assert by_scenario["unreadable"]["reference"] is None
    assert by_scenario["missing_vendor"]["reference"]["vendor_name"] is None
    assert by_scenario["missing_total"]["reference"]["total"] is None
    assert by_scenario["minimal_fields"]["reference"]["total"] is None
    assert by_scenario["minimal_fields"]["expected_route"] == "human_review"
    for scenario in ("unknown_currency", "mixed_currency"):
        assert by_scenario[scenario]["reference"]["currency"] is None
    for scenario in ("ambiguous_separator", "ambiguous_total_label"):
        assert by_scenario[scenario]["reference"]["total"] is None


def test_expanded_quality_and_semantic_cases(modules):
    controlled, plan = modules
    cases = controlled.cases()
    for partition in ("dev", "holdout"):
        selected = [c for c in cases if c["partition"] == partition]
        by_scenario = {c["scenario"]: c for c in selected}
        for scenario in ("severe_blur", "low_resolution", "low_contrast", "non_receipt"):
            assert by_scenario[scenario]["expected_route"] == "reject_unreadable"
            assert by_scenario[scenario]["reference"] is None
        assert by_scenario["cropped"]["expected_route"] == "human_review"
        assert any(c["semantic_variant"] and c["scenario"] == "clean" for c in selected)
    assert plan.DEV_PER_PRIMARY * 2 == 100
    assert plan.GOLDEN_PER_PRIMARY * 2 == 20
    assert plan.HOLDOUT_TARGET == 200


def test_selection_is_reproducible_and_stratified(modules):
    _, s = modules
    rows = [
        s.Record(f"r{i}", "pk", str(i % 3), "vendor", "font", (str(i),), i, str(i))
        for i in range(30)
    ]
    first = s.sample(rows, 9, "test")
    second = s.sample(list(reversed(rows)), 9, "test")
    assert [r.id for r in first] == [r.id for r in second]
    assert {r.stratum for r in first} == {"0", "1", "2"}
    assert len({r.id for r in first}) == 9
    with pytest.raises(ValueError):
        s.sample(rows, 31, "test")


def test_overlap_catches_sibling_images_and_text(modules):
    _, s = modules
    r = s.Record("a", "intl", "US", "v", "f", ("h1", "h2"), 0, "a receipt total 100")
    same_sibling = s.Record("b", "intl", "US", "v", "f", ("h2",), 5, "different")
    same_text = s.Record("c", "intl", "US", "v", "f", ("h3",), 20, "a receipt total 100")
    result = s.distinct([r], [same_sibling, same_text])
    assert result == {"exact": ["b", "c"], "near": []}


def test_frozen_manifest_refuses_overwrite(modules, monkeypatch, tmp_path):
    _, s = modules
    split = tmp_path / "data/splits"
    split.mkdir(parents=True)
    (split / "test_ids.txt").write_text("frozen:id", encoding="utf-8")
    monkeypatch.setattr(s, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="already frozen"):
        s.prepare(tmp_path)
    assert (split / "test_ids.txt").read_text(encoding="utf-8") == "frozen:id"


def test_near_duplicate_screen_detects_small_changes(modules):
    _, s = modules
    a = "abcdefghijklmnopqrstuvwxyz0123456789" * 10
    b = a[:180] + "X" + a[181:]
    first = s.Record("source:a", "intl", "US", "v", "f", ("hash1",), 0, a)
    second = s.Record("source:b", "intl", "US", "v", "f", ("hash2",), 1, b)
    visually_different = s.Record("source:c", "intl", "US", "v", "f", ("hash3",), 255, b)
    assert s.distinct([first], [second, visually_different]) == {"exact": [], "near": ["source:b"]}


def test_source_verifier_fails_closed(monkeypatch, tmp_path, modules):
    import hashlib

    import download

    data = b"approved source bytes"
    path = tmp_path / "source.parquet"
    path.write_bytes(data)
    expected = hashlib.sha256(data).hexdigest()
    monkeypatch.setattr(download, "SOURCES", {"source.parquet": expected})
    assert download.verify_sources(tmp_path)["source.parquet"]["sha256"] == expected
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="fingerprint mismatch"):
        download.verify_sources(tmp_path)
