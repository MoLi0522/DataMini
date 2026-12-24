# -*- coding: utf-8 -*-
"""Analysis v2: reason breakdown, conditional metrics, parameter sweeps, error list."""
from __future__ import annotations

import json
import os
from pathlib import Path
from collections import Counter

from hallmark.dataset.loader import load_split

WORK = Path(os.environ.get("DCV_WORK", str(Path(__file__).resolve().parent)))
OUT = WORK / "analysis2.md"


def load_feat(split):
    return {json.loads(l)["bibtex_key"]: json.loads(l)
            for l in open(WORK / f"features_{split}.jsonl", encoding="utf-8") if l.strip()}


def decide(rec, t_title=85, t_auth=0.25, t_year=1, use_meta=True):
    """Return (label, reason)."""
    if not rec["has_doi"]:
        return "VALID", "no_doi"
    if rec["doi_resolves"] is False:
        return "HALLUCINATED", "doi_dead"
    if rec["doi_resolves"] is None:
        return "VALID", "doi_indeterminate"
    if not rec["crossref_found"]:
        return "VALID", "no_crossref"
    if not use_meta:
        return "VALID", "meta_off"
    if rec["title_ratio"] is not None and rec["title_ratio"] < t_title:
        return "HALLUCINATED", "title"
    if rec["author_overlap"] is not None and rec["author_overlap"] < t_auth:
        return "HALLUCINATED", "author"
    if rec["year_diff"] is not None and rec["year_diff"] > t_year:
        return "HALLUCINATED", "year"
    return "VALID", "agree"


def rates(entries, feats, **kw):
    tp = fp = tn = fn = 0
    reasons = Counter()
    for e in entries:
        rec = feats.get(e.bibtex_key)
        if rec is None:
            continue
        lab, why = decide(rec, **kw)
        reasons[why] += 1
        p, t = lab == "HALLUCINATED", e.label == "HALLUCINATED"
        if t and p:
            tp += 1
        elif t:
            fn += 1
        elif p:
            fp += 1
        else:
            tn += 1
    dr = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return dr, fpr, tp, fp, reasons


dev_e, test_e = load_split("dev_public"), load_split("test_public")
dev_f, test_f = load_feat("dev_public"), load_feat("test_public")

L = []
L.append("## A. 判定理由分布与命中（title85/author0.25/year1）\n")
for name, E, F in (("dev", dev_e, dev_f), ("test", test_e, test_f)):
    dr, fpr, tp, fp, reasons = rates(E, F)
    L.append(f"- {name}: DR={dr:.3f} FPR={fpr:.3f} TP={tp} FP={fp}; 理由分布={dict(reasons)}")

L.append("\n## B. 仅在 Crossref 有记录的条目上（use_meta）\n")
for name, E, F in (("dev", dev_e, dev_f), ("test", test_e, test_f)):
    sub = [e for e in E if F.get(e.bibtex_key, {}).get("crossref_found")]
    dr, fpr, tp, fp, _ = rates(sub, F)
    nh = sum(1 for e in sub if e.label == "HALLUCINATED")
    L.append(f"- {name}: n={len(sub)} (pos={nh}) DR={dr:.3f} FPR={fpr:.3f}")

L.append("\n## C. author 阈值扫描（title85, year1）\n")
L.append("| t_author | dev DR | dev FPR | test DR | test FPR |")
L.append("|---|---|---|---|---|")
for ta in (0.0, 0.15, 0.25, 0.34, 0.5, 0.75, 0.9):
    d = rates(dev_e, dev_f, t_auth=ta)[:2]
    t = rates(test_e, test_f, t_auth=ta)[:2]
    L.append(f"| {ta} | {d[0]:.3f} | {d[1]:.3f} | {t[0]:.3f} | {t[1]:.3f} |")

L.append("\n## D. year 容差扫描（title85, author0.25）\n")
L.append("| t_year | dev DR | dev FPR | test DR | test FPR |")
L.append("|---|---|---|---|---|")
for ty in (0, 1, 2, 3, 5):
    d = rates(dev_e, dev_f, t_year=ty)[:2]
    t = rates(test_e, test_f, t_year=ty)[:2]
    L.append(f"| {ty} | {d[0]:.3f} | {d[1]:.3f} | {t[0]:.3f} | {t[1]:.3f} |")

L.append("\n## E. title 阈值扫描（author0.25, year1）\n")
L.append("| t_title | dev DR | dev FPR | test DR | test FPR |")
L.append("|---|---|---|---|---|")
for tt in (40, 50, 60, 70, 80, 85, 90, 95):
    d = rates(dev_e, dev_f, t_title=tt)[:2]
    t = rates(test_e, test_f, t_title=tt)[:2]
    L.append(f"| {tt} | {d[0]:.3f} | {d[1]:.3f} | {t[0]:.3f} | {t[1]:.3f} |")

L.append("\n## F. 漏检样例（test，按类型去重）\n")
L.append("| 类型 | 标题片段 | 有DOI | DOI状态 | Crossref | 标题比 | 作者重合 | 年差 |")
L.append("|---|---|---|---|---|---|---|---|")
seen = set()
for e in test_e:
    if e.label != "HALLUCINATED":
        continue
    rec = test_f.get(e.bibtex_key)
    if rec is None or decide(rec)[0] == "HALLUCINATED":
        continue
    typ = str(e.hallucination_type)
    if typ in seen:
        continue
    seen.add(typ)
    title = (e.fields.get("title") or "")[:30].replace("|", "/")
    L.append(f"| {typ} | {title} | {rec['has_doi']} | {rec['doi_resolves']} | {rec['crossref_found']} | "
             f"{rec['title_ratio']} | {rec['author_overlap']} | {rec['year_diff']} |")

L.append("\n## G. 覆盖与成本\n")
for name, F, E in (("dev", dev_f, dev_e), ("test", test_f, test_e)):
    n = len(F)
    has_doi = sum(1 for r in F.values() if r["has_doi"])
    cr = sum(1 for r in F.values() if r["crossref_found"])
    dead = sum(1 for r in F.values() if r["doi_resolves"] is False)
    indet = sum(1 for r in F.values() if r["doi_resolves"] is None)
    alive = sum(1 for r in F.values() if r["doi_resolves"] is True)
    L.append(f"- {name}: n={n}; 有DOI {has_doi} ({has_doi/n:.1%}); 解析成功 {alive}; 明确失效 {dead}; "
             f"不确定 {indet} ({indet/n:.1%}); Crossref 命中 {cr} ({cr/n:.1%})")

OUT.write_text("\n".join(L), encoding="utf-8")
print("\n".join(L))
