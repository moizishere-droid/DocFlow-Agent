"""Generate Phase 02 offline audit summary; model evaluation reporting is pending."""

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def make_audit_report() -> Path:
    source = ROOT / "eval/results/phase02_audit.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    coverage = data["dev_reference_vendor_coverage"]
    lines = [
        "# Phase 02 — generated offline dataset audit",
        "",
        "This is preparation evidence only, not OCR/LLM accuracy or approval coverage.",
        "",
        f"- Pinned files verified: {len(data['sources'])}",
        f"- Primary development: {data['dev']}; golden subset: {data['golden']}",
        f"- Independent synthetic registry seed documents: {data['seed_records']}",
        f"- Normalized registry names including fictional vendors: {data['registry_names']}",
        "",
        "| Cohort | Known reference vendor | Usable vendor labels | Label coverage |",
        "|---|---:|---:|---:|",
    ]
    for key, row in coverage.items():
        rate = row["reference_coverage"]
        display = f"{rate:.1%}" if rate is not None else "N/A"
        lines.append(f"| {key} | {row['known']} | {row['labeled']} | {display} |")
    lines.extend(
        [
            "",
            f"- Provisional primary candidates: {data['provisional_primary']}",
            f"- Provisional CORD candidates: {data['provisional_cord']} (privacy clearance pending)",
            f"- Authored controlled holdout cases: {data['controlled_holdout']}; "
            f"expected positives: {data['controlled_expected_positive']}",
            f"- Prepared provisional candidates (not frozen): "
            f"{data['provisional_primary'] + data['provisional_cord'] + data['controlled_holdout']}",
            f"- Target including quarantined SROIE: {data['holdout_target']}; "
            f"maximum paid extraction calls for full comparison: "
            f"{data['maximum_paid_calls_if_full_comparison']} (planning bound, not a cost estimate).",
            f"- SROIE: {data['sroie']}",
            f"- Test frozen: {data['frozen_test']}",
            f"- Paid model calls: {data['paid_calls']}",
            "",
            "The reference-name coverage does not measure actual OCR vendor matches or approval.",
            "Exact and heuristic near-duplicate checks do not prove template independence.",
            "See phase02_audit.json for source fingerprints, leakage and privacy triage counts.",
        ]
    )
    integrity = data["controlled_integrity"]
    lines.extend(
        [
            "",
            f"- Controlled PNGs decoded: "
            f"{integrity['dev']['png_decoded'] + integrity['holdout']['png_decoded']}; "
            f"PDF header-only checks: "
            f"{integrity['dev']['pdf_header_only'] + integrity['holdout']['pdf_header_only']}.",
            f"- Controlled exact cross-split byte overlaps: "
            f"{integrity['exact_cross_split_overlap']}.",
        ]
    )
    notebook_checks = ROOT / "eval/results/phase02_notebook_checks.json"
    dev_manifest = ROOT / "data/prepared/dev_manifest.json"
    if notebook_checks.is_file() and dev_manifest.is_file():
        checks = json.loads(notebook_checks.read_text(encoding="utf-8"))
        manifest_sha = hashlib.sha256(dev_manifest.read_bytes()).hexdigest()
        if checks["dev_manifest_sha256"] == manifest_sha:
            lines.extend(["", "## Executed notebook checks", ""])
            lines.append(
                f"- Development images decoded: {checks['dev_images_decoded']}; "
                f"unique hashes: {checks['unique_dev_images']}."
            )
            lines.append(
                f"- Controlled development images verified: "
                f"{checks['controlled_dev_images_verified']}."
            )
            for key, title in (
                ("pk_arithmetic", "Pakistan amount annotations"),
                ("intl_tax_inclusive", "International tax-inclusive annotations"),
                ("intl_tax_exclusive", "International tax-exclusive annotations"),
            ):
                result = checks[key]
                lines.append(f"- {title}: {result['passed']}/{result['total']} consistent.")
            qty = checks["pk_qty_gt_one"]
            lines.append(
                f"- Pakistan development lines with quantity > 1: "
                f"{qty['lines']}/{qty['total']} (printed unit-price evidence requires review)."
            )
        else:
            lines.extend(["", "Notebook checks are stale for the current dev manifest."])
    output = ROOT / "eval/results/phase02_audit.md"
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


def make_ocr_report() -> Path:
    directory = ROOT / "eval/results/phase03"
    quality = json.loads((directory / "quality.json").read_text(encoding="utf-8"))
    lines = [
        "# Phase 03 - generated development-only OCR research",
        "",
        "Physical input quality is not receipt semantics, field extraction, or approval accuracy.",
        "",
        f"- Matched development cases: {quality['sample_count']}",
        f"- Median local quality measurement time: {quality['median_measurement_ms']:.2f} ms",
        f"- Environment: {quality['environment']}",
        "",
        "| Policy | Presumed-readable primary reuploads | Labeled readable reuploads | Physical unusable reuploads | Readable nonreceipt reuploads |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, data in quality["policy_comparison"].items():
        cols = [
            f"{data[k]['reupload']}/{data[k]['count']}"
            for k in (
                "primary_proxy",
                "controlled_readable",
                "controlled_physical_unusable",
                "controlled_nonreceipt",
            )
        ]
        lines.append(f"| {name} | " + " | ".join(cols) + " |")
    conservative = quality["policy_comparison"]["conservative"]
    primary = conservative["primary_proxy"]
    lines += [
        "",
        f"- Primary borderline cases continuing to OCR: {primary['borderline']}/{primary['count']}",
        "- Unreadable physical fixtures and semantic non-receipt are reported separately.",
        "- Primary receipts are presumed readable, not independently adjudicated for readability.",
        "- Dev calibration is not a held-out reliability estimate.",
        f"- Thresholds: {quality['thresholds']}",
        "",
        "## OCR recognition results",
        "",
    ]
    manifest = hashlib.sha256((ROOT / "data/prepared/dev_manifest.json").read_bytes()).hexdigest()
    case_sets = {}
    candidates = {}
    for name in ("tesseract", "paddle"):
        path = directory / f"{name}.json"
        if not path.exists():
            progress_path = directory / f"{name}_progress.json"
            if progress_path.exists():
                progress = json.loads(progress_path.read_text(encoding="utf-8"))
                done = [r for r in progress["rows"] if r["variant"] == "original"]
                if (
                    progress.get("dev_manifest_sha256") == manifest
                    and len(done) == 116
                    and len({r["id"] for r in done}) == 116
                ):
                    # Complete original baseline is usable even as preprocessing runs; do not rank final engines yet.
                    import sys

                    if str(ROOT) not in sys.path:
                        sys.path.insert(0, str(ROOT))
                    from eval.ocr_experiment import summarize_ocr

                    row = summarize_ocr([r for r in done if r["cohort"] in {"pk", "intl"}])["all"]
                    money = [
                        v for k, v in row["evidence"].items() if k in {"total", "subtotal", "tax"}
                    ]
                    lines += [
                        "",
                        f"### {name} (completed original baseline; full run pending)",
                        "",
                        f"- Configuration: {progress['metadata']}",
                        f"- Primary nonempty: {row['success_with_text']}/{row['documents']}; total literal recall: {row['evidence']['total']['hits']}/{row['evidence']['total']['eligible']}; pooled money recall: {sum(v['hits'] for v in money)}/{sum(v['eligible'] for v in money)}; CER: {row['cer']['rate']:.1%}; median local latency: {row['median_ms']:.2f} ms.",
                        f"- Recorded attempts at report snapshot: {len(progress['rows'])}/260. Preprocessing/retry/profile and final ranking remain pending.",
                    ]
                    continue
            lines.append(f"- {name}: pending; no complete original OCR baseline.")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("dev_manifest_sha256") != manifest or data.get("status") != "executed":
            lines.append(f"- {name}: stale/incomplete results; do not compare.")
            continue
        pairs = [(r["id"], r["variant"]) for r in data["rows"]]
        case_sets[name] = set(pairs)
        if len(pairs) != len(case_sets[name]) or len(pairs) != 260:
            lines.append(f"- {name}: unexpected duplicate/missing pair(s); not selection evidence.")
            del case_sets[name]
            continue
        lines.extend(
            [
                "",
                f"### {name}",
                "",
                f"Configuration: {data['metadata']}",
                "",
                "| Cohort | Nonempty OCR | CER | WER | Total literal recall | Median ms |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        # Derive additional aggregates from the saved case-level counts, not rounded means.
        import sys

        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from eval.ocr_experiment import summarize_ocr

        def pct(value):
            return "N/A" if value is None else f"{value:.1%}"

        def total_display(row):
            total = row["evidence"].get("total", {})
            return f"{total['hits']}/{total['eligible']} ({pct(total['rate'])})" if total else "N/A"

        original = [r for r in data["rows"] if r["variant"] == "original"]
        primary_rows = [r for r in original if r["cohort"] in {"pk", "intl"}]
        primary = summarize_ocr(primary_rows)["all"]
        candidates[name] = primary
        baseline = {**data["baseline"], "primary-only": primary}
        for cohort, row in baseline.items():
            lines.append(
                f"| {cohort} | {row['success_with_text']}/{row['documents']} | {pct(row['cer']['rate'])} | {pct(row['wer']['rate'])} | {total_display(row)} | {row['median_ms']:.2f} |"
            )
        lines += [
            "",
            "**Primary-only literal evidence:** "
            + "; ".join(
                f"{field}: {v['hits']}/{v['eligible']} ({pct(v['rate'])})"
                for field, v in primary["evidence"].items()
            ),
            "",
            "| International locale (no oracle language hint) | Nonempty | CER | Total literal recall |",
            "|---|---:|---:|---:|",
        ]
        intl = [r for r in original if r["cohort"] == "intl"]
        for locale in sorted({r["stratum"] for r in intl}):
            row = summarize_ocr([r for r in intl if r["stratum"] == locale])["all"]
            lines.append(
                f"| {locale} | {row['success_with_text']}/{row['documents']} | {pct(row['cer']['rate'])} | {total_display(row)} |"
            )
        lines += [
            "",
            "| Variant (same golden + controlled dev subset) | Nonempty | CER | Total literal recall | Median ms |",
            "|---|---:|---:|---:|---:|",
        ]
        for variant, cohort in data["preprocessing_matched_subset"].items():
            row = cohort["all"]
            lines.append(
                f"| {variant} | {row['success_with_text']}/{row['documents']} | {pct(row['cer']['rate'])} | {total_display(row)} | {row['median_ms']:.2f} |"
            )
        retry = data["retry_empty_or_error"]
        lines += [
            "",
            f"- Fixed contrast retry: {retry['recovered_text']}/{retry['eligible']} empty/error cases returned text (not field validation; N/A when denominator zero).",
        ]
        profile_path = directory / f"{name}_profile.json"
        if profile_path.is_file():
            profile = json.loads(profile_path.read_text(encoding="utf-8"))
            if (
                profile.get("dev_manifest_sha256") == manifest
                and profile["configuration"] == data["metadata"]
            ):
                lines += [
                    "",
                    f"- 8-document fresh-process profile: sampled peak process-tree RSS {profile['observed_peak_tree_rss_mib']:.1f} MiB; includes loaded dev data, initialization and subprocesses; not AWS sizing.",
                    f"- Initialization: {profile['initialization_ms']:.2f} ms; profile OCR median: {profile['median_ocr_ms']:.2f} ms; nonempty: {profile['nonempty']}/{profile['cases']}.",
                ]
    if len(case_sets) == 2:
        match = case_sets["tesseract"] == case_sets["paddle"]
        lines += [
            "",
            f"- Matched exact document/variant pairs: {'PASS' if match else 'FAIL'} ({len(case_sets['tesseract'])} per engine).",
        ]
        if match and all(v["documents"] == 100 for v in candidates.values()):
            opportunities = {
                name: {k: v["eligible"] for k, v in candidate["evidence"].items()}
                for name, candidate in candidates.items()
            }
            if opportunities["tesseract"] == opportunities["paddle"]:

                def ranking(name):
                    row = candidates[name]
                    money = [
                        v for k, v in row["evidence"].items() if k in {"total", "subtotal", "tax"}
                    ]
                    return (
                        row["evidence"]["total"]["rate"],
                        sum(v["hits"] for v in money) / sum(v["eligible"] for v in money),
                        -row["cer"]["rate"],
                        -row["median_ms"],
                    )

                order = sorted(candidates, key=ranking, reverse=True)
                lines += [
                    "",
                    "## Dev-only selection recommendation",
                    "",
                    "Predeclared order: primary total literal recall, pooled printed total/subtotal/tax recall, lower normalized CER, then lower median local latency. This is engineering calibration, not a statistical significance test or validated auto-approval accuracy.",
                    "",
                    "| Engine | Total literal recall | Pooled money recall | CER | Median ms |",
                    "|---|---:|---:|---:|---:|",
                ]
                for name in order:
                    total, money, neg_cer, neg_ms = ranking(name)
                    lines.append(
                        f"| {name} | {total:.1%} | {money:.1%} | {-neg_cer:.1%} | {-neg_ms:.2f} |"
                    )
                lines += [
                    "",
                    f"- Ranked first by declared criteria: **{order[0]}**. Review failure categories, language coverage and resource profile before pinning deployment defaults.",
                ]
            else:
                lines += [
                    "",
                    "- Evidence opportunity denominators do not agree; do not rank candidates.",
                ]
    smoke_path = directory / "smoke.json"
    if smoke_path.exists():
        smoke = json.loads(smoke_path.read_text(encoding="utf-8"))
        lines += [
            "",
            "- Synthetic smoke: " + ", ".join(f"{k}={v['status']}" for k, v in smoke.items()),
        ]
    selected_path = directory / "selected_ocr_check.json"
    if selected_path.is_file():
        selected = json.loads(selected_path.read_text(encoding="utf-8"))
        if selected.get("dev_manifest_sha256") == manifest:
            lines += ["", "## Local selected-engine verification", ""]
            lines.append(
                "- Duplicate dev fixture (review still required, routing not executed): "
                + "; ".join(
                    f"{a['variant']}={a['status']}, total literal hit={a['total_literal_hit']}"
                    for a in selected["attempts"]
                )
                + ". Retry trigger uses a reference literal only in this offline experiment."
            )
            lines.append(
                "- Hard quality screens: "
                + "; ".join(
                    f"{r['scenario']}={r['quality']['status']}, OCR attempts={r['attempts']}"
                    for r in selected["hard_screen"]
                )
                + "."
            )
            paddle_path = directory / "paddle.json"
            if paddle_path.is_file():
                paddle_data = json.loads(paddle_path.read_text(encoding="utf-8"))
                if paddle_data.get("dev_manifest_sha256") == manifest:
                    empty = [
                        row
                        for row in paddle_data["rows"]
                        if row["variant"] == "original" and row["status"] == "empty"
                    ]
                    rejected = {
                        row["scenario"]
                        for row in selected["hard_screen"]
                        if row["quality"]["status"] == "reupload" and row["attempts"] == 0
                    }
                    screened = sum(
                        row["cohort"] == "controlled" and row["stratum"] in rejected
                        for row in empty
                    )
                    lines.append(
                        f"- Contrast recovery above is an experimental ablation, not the selected retry policy. "
                        f"Paddle original empty cases screened as physically unusable: {screened}/{len(empty)}."
                    )
    lines += [
        "",
        "Only comparable completed runs can support engine selection; all engine results are development-only. Zero paid model calls.",
    ]
    output = directory / "summary.md"
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


def make_validation_report() -> Path:
    directory = ROOT / "eval/results/phase04"
    data = json.loads((directory / "validation.json").read_text(encoding="utf-8"))
    ref, mapping, numbers, validators = (
        data[k] for k in ("currency_reference", "mapping", "numeric", "validation")
    )
    lines = [
        "# Phase 04 - generated development-only validation research",
        "",
        "These are authored deterministic tests, not model extraction or approval accuracy.",
        "",
        f"- SIX ISO reference publication: {ref['publication_date']}; SHA-256: `{ref['sha256']}`.",
        f"- Distinct ISO codes: {ref['distinct_codes']}; entries with supported numeric minor units: {ref['numeric_minor_unit_codes']} (not a claim of tested receipt layouts).",
        f"- Date reference: {data['reference_date']}.",
        "",
        "| Experiment | Result |",
        "|---|---:|",
        f"| Exact matching (incl. correct unknown abstentions) | {mapping['exact_hits']}/{mapping['count']} |",
        f"| Contextual label matching (same authored examples) | {mapping['contextual_hits']}/{mapping['count']} |",
        f"| Reference-driven number examples | {numbers['hits']}/{numbers['count']} |",
        f"| Expected local-check passes | {validators['correct_pass']}/{validators['expected_pass']} |",
        f"| Expected blocked cases | {validators['correct_block']}/{validators['expected_block']} |",
        f"| Designed failure check detected | {validators['expected_failure_check_detected']}/{validators['expected_block']} |",
        "",
        "| Fictional dev scenario | Expected local pass | Observed local pass | Intended blocker |",
        "|---|---|---|---|",
    ]
    for row in validators["rows"]:
        lines.append(
            f"| {row['scenario']} | {row['expected_local_pass']} | {row['observed_local_pass']} | {row['expected_check'] or 'N/A'} |"
        )
    path = directory / "ocr_hint_probe.json"
    if path.is_file():
        probe = json.loads(path.read_text(encoding="utf-8"))
        lines += [
            "",
            "## Live selected-OCR hint coverage",
            "",
            probe["scope"],
            "",
            "| Cohort | Submitted | Screened | Nonempty OCR | Gross total hint | Tax hint | Subtotal hint |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for cohort, group in probe["groups"].items():
            lines.append(
                f"| {cohort} | {group['submitted']} | {group.get('screened', 0)} | {group.get('nonempty', 0)} | {group.get('hint_total', 0)} | {group.get('hint_tax', 0)} | {group.get('hint_subtotal', 0)} |"
            )
        before_path = directory / "ocr_hint_probe_before.json"
        if before_path.is_file():
            before = json.loads(before_path.read_text(encoding="utf-8"))
            if before["engine"] == probe["engine"] and all(
                before["groups"][key]["submitted"] == group["submitted"]
                for key, group in probe["groups"].items()
            ):
                lines += [
                    "",
                    "Same development subset before/after recognizing standalone labels (hint coverage, not field accuracy):",
                    "",
                    "| Cohort | Gross total hint before → after | Tax hint before → after | Subtotal hint before → after |",
                    "|---|---:|---:|---:|",
                ]
                for key, group in probe["groups"].items():
                    b = before["groups"][key]
                    lines.append(
                        f"| {key} | {b.get('hint_total', 0)} → {group.get('hint_total', 0)} | {b.get('hint_tax', 0)} → {group.get('hint_tax', 0)} | {b.get('hint_subtotal', 0)} → {group.get('hint_subtotal', 0)} |"
                    )
    else:
        lines += ["", "Live OCR hint probe pending; no coverage claim."]
    lines += [
        "",
        "Local checks do not authorize approval. Vendor lookup, duplicate check, independent extraction, human review and graph/API integration are separate phases.",
        f"Paid calls: {data['paid_calls']}; AWS resources created: {data['aws_resources_created']}; held-out used: {data['heldout_used']}.",
    ]
    output = directory / "summary.md"
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", action="store_true", help="Generate the Phase 03 dev OCR summary")
    parser.add_argument("--audit", action="store_true", help="Generate the offline audit summary")
    parser.add_argument(
        "--validation", action="store_true", help="Generate Phase 04 validation research"
    )
    parser.add_argument("--run-id", help="Reserved for later model evaluation reports")
    args = parser.parse_args()
    if args.ocr and not args.audit and not args.validation and not args.run_id:
        print(make_ocr_report().relative_to(ROOT))
    elif args.audit and not args.run_id and not args.ocr and not args.validation:
        print(make_audit_report().relative_to(ROOT))
    elif args.validation and not args.run_id and not args.audit and not args.ocr:
        print(make_validation_report().relative_to(ROOT))
    else:
        parser.error(
            "Model evaluation reporting is not implemented yet; use --audit, --ocr or --validation"
        )
