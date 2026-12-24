# -*- coding: utf-8 -*-
"""Turn DCV evidence into predictions; tune thresholds on dev, report on dev/test."""
from __future__ import annotations

import json
import os
import itertools
import math
from pathlib import Path

from hallmark.dataset.loader import load_split
from hallmark.dataset.schema import Prediction

WORK = Path(os.environ.get("DCV_WORK", str(Path(__file__).resolve().parent)))


def load_features(split: str) -> dict[str, dict]:
    p = WORK / f"features_{split}.jsonl"
    rows = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["bibtex_key"]] = r
    return rows


def predict(rec: dict, t: tuple[float, float, int]) -> tuple[str, float, str]:
    t_title, t_auth, t_year = t
    if not rec["has_doi"]:
        return "VALID", 0.5, "no DOI"
    if rec["doi_resolves"] is False:
        return "HALLUCINATED", 0.85, "DOI does not resolve"
    if rec["doi_resolves"] is None:
        return "VALID", 0.5, "DOI check indeterminate"
    # DOI resolves: cross-check metadata
    if not rec["crossref_found"]:
        return "VALID", 0.6, "DOI resolves, no Crossref record"
    why = []
    if rec["title_ratio"] is not None and rec["title_ratio"] < t_title:
        why.append(f"title~{rec['title_ratio']:.0f}")
    if rec["author_overlap"] is not None and rec["author_overlap"] < t_auth:
        why.append(f"authors~{rec['author_overlap']:.2f}")
    if rec["year_diff"] is not None and rec["year_diff"] > t_year:
        why.append(f"year±{rec['year_diff']}")
    if why:
        return "HALLUCINATED", 0.8, "metadata mismatch: " + ", ".join(why)
    return "VALID", 0.8, "DOI + metadata agree"


def confusion(entries, feats, t):
    tp = fp = tn = fn = 0
    unk = 0
    for e in entries:
        rec = feats.get(e.bibtex_key)
        if rec is None:
            unk += 1
            continue
        label, _, _ = predict(rec, t)
        truth = e.label == "HALLUCINATED"
        pred = label == "HALLUCINATED"
        if truth and pred:
            tp += 1
        elif truth and not pred:
            fn += 1
        elif not truth and pred:
            fp += 1
        else:
            tn += 1
    return tp, fp, tn, fn, unk


def metrics(c):
    tp, fp, tn, fn, _ = c
    dr = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    prec = tp / (tp + fp) if tp + fp else 0.0
    f1 = 2 * prec * dr / (prec + dr) if prec + dr else 0.0
    denom = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    mcc = (tp * tn - fp * fn) / denom if denom else 0.0
    return dict(DR=dr, FPR=fpr, F1=f1, MCC=mcc, TP=tp, FP=fp, TN=tn, FN=fn)


def main():
    dev = load_split("dev_public")
    test = load_split("test_public")
    fdev = load_features("dev_public")
    ftest = load_features("test_public")

    grid = list(itertools.product([60, 70, 75, 80, 85, 90], [0.0, 0.25, 0.34, 0.5, 0.75], [0, 1, 2, 3]))
    best = None
    for t in grid:
        m = metrics(confusion(dev, fdev, t))
        key = (round(m["MCC"], 6), round(m["F1"], 6))
        if best is None or key > best[0]:
            best = (key, t, m)
    (_, best_t, best_m) = best
    print("best thresholds on dev (by MCC):", best_t)
    print("dev  :", {k: round(v, 3) if isinstance(v, float) else v for k, v in best_m.items()})

    # ablation: DOI-only behaviour from the same features (no metadata check)
    t_doi = (0, 0, 99)  # never flag on metadata
    m_doi_dev = metrics(confusion(dev, fdev, t_doi))
    print("dev DOI-only (from features):", {k: round(v, 3) if isinstance(v, float) else v for k, v in m_doi_dev.items()})

    m_test = metrics(confusion(test, ftest, best_t))
    m_doi_test = metrics(confusion(test, ftest, t_doi))
    print("test DCV   :", {k: round(v, 3) if isinstance(v, float) else v for k, v in m_test.items()})
    print("test DOIonly:", {k: round(v, 3) if isinstance(v, float) else v for k, v in m_doi_test.items()})

    # write predictions for hallmark's own evaluator (raw and prescreening-merged)
    from hallmark.baselines.prescreening import prescreen_entries, merge_with_predictions

    for split, entries, feats in (("dev_public", dev, fdev), ("test_public", test, ftest)):
        out = WORK / f"pred_dcv_{split}.jsonl"
        out_ps = WORK / f"pred_dcv_ps_{split}.jsonl"
        raw = []
        for e in entries:
            rec = feats.get(e.bibtex_key)
            if rec is None:
                continue
            label, conf, reason = predict(rec, best_t)
            raw.append({"bibtex_key": e.bibtex_key, "label": label,
                        "confidence": conf, "reason": reason})
        out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in raw), encoding="utf-8")

        blind = [e.to_blind() for e in entries]
        preds = [Prediction(**r) for r in raw]
        pre = prescreen_entries(blind)
        merged = merge_with_predictions(blind, preds, pre)
        out_ps.write_text("\n".join(json.dumps({
            "bibtex_key": p.bibtex_key, "label": p.label,
            "confidence": p.confidence, "reason": p.reason,
        }, ensure_ascii=False) for p in merged), encoding="utf-8")
        print("wrote", out, "and", out_ps)

    # per-type detection on test with best thresholds
    import collections
    per = collections.defaultdict(lambda: [0, 0])
    for e in test:
        rec = ftest.get(e.bibtex_key)
        if rec is None:
            continue
        label, _, _ = predict(rec, best_t)
        k = str(e.hallucination_type or "VALID")
        per[k][1] += 1
        if label == "HALLUCINATED":
            per[k][0] += 1
    print("\nper-type (test_public):")
    for k, (d, n) in sorted(per.items(), key=lambda kv: -kv[1][1]):
        print(f"  {k:26s} {d:4d}/{n:4d} ({d/n:.3f})")


if __name__ == "__main__":
    main()
