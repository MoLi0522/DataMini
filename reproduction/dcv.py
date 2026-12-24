# -*- coding: utf-8 -*-
"""DCV: DOI + Crossref metadata cross-check verifier for HALLMARK.

Stage 1 collects per-entry evidence (DOI resolution + Crossref record) and caches
it to JSONL. Stage 2 turns evidence into predictions for a given threshold set.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import httpx
from rapidfuzz import fuzz

from hallmark.dataset.loader import load_split

WORK = Path(os.environ.get("DCV_WORK", str(Path(__file__).resolve().parent)))
MAILTO = "zhanggaojun@example.edu"  # Crossref polite pool
UA = "HALLMARK-DCV/1.0 (mailto:%s)" % MAILTO


def norm_text(s: str) -> str:
    s = s or ""
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.lower()
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def surname(author: str) -> str:
    author = author.strip()
    if "," in author:
        return norm_text(author.split(",")[0])
    parts = norm_text(author).split(" ")
    return parts[-1] if parts else ""


def bib_authors(field: str) -> list[str]:
    if not field:
        return []
    out = []
    for chunk in re.split(r"\s+and\s+", field):
        c = chunk.strip()
        if c:
            s = surname(c)
            if s:
                out.append(s)
    return out


def crossref_authors(msg: dict) -> list[str]:
    out = []
    for a in msg.get("author", []) or []:
        fam = norm_text(a.get("family", "") or a.get("name", ""))
        if fam:
            out.append(fam)
    return out


def author_overlap(bib: list[str], cr: list[str]) -> float | None:
    if not bib or not cr:
        return None
    hit = 0
    for b in bib:
        if any(fuzz.ratio(b, c) >= 85 for c in cr):
            hit += 1
    return hit / len(bib)


def clean_doi(raw: str) -> str:
    d = (raw or "").strip()
    for p in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
        if d.lower().startswith(p):
            d = d[len(p):]
    return d.strip()


def probe(entry, client: httpx.Client) -> dict:
    f = entry.fields
    doi = clean_doi(f.get("doi", ""))
    rec = {
        "bibtex_key": entry.bibtex_key,
        "has_doi": bool(doi),
        "doi": doi,
        "doi_resolves": None,
        "crossref_found": False,
        "title_ratio": None,
        "author_overlap": None,
        "year_diff": None,
        "venue_ratio": None,
        "cr_title": "",
        "cr_year": None,
    }
    if not doi:
        return rec

    url = f"https://doi.org/{doi}"
    try:
        r = client.head(url, follow_redirects=True, timeout=log_timeout())
        if r.status_code == 200:
            rec["doi_resolves"] = True
        elif r.status_code in (404, 410):
            rec["doi_resolves"] = False
        else:
            rec["doi_resolves"] = None
    except Exception:
        rec["doi_resolves"] = None

    try:
        cr = client.get(f"https://api.crossref.org/works/{doi}",
                        params={"mailto": MAILTO}, timeout=log_timeout())
        if cr.status_code == 200:
            msg = cr.json().get("message", {})
            rec["crossref_found"] = True
            cr_title = (msg.get("title") or [""])[0]
            rec["cr_title"] = cr_title
            rec["title_ratio"] = round(fuzz.token_set_ratio(
                norm_text(f.get("title", "")), norm_text(cr_title)), 1)
            ov = author_overlap(bib_authors(f.get("author", "")), crossref_authors(msg))
            rec["author_overlap"] = None if ov is None else round(ov, 3)
            try:
                cr_year = msg["issued"]["date-parts"][0][0]
                rec["cr_year"] = cr_year
                by = re.findall(r"\d{4}", f.get("year", "") or "")
                if by:
                    rec["year_diff"] = abs(int(by[0]) - int(cr_year))
            except Exception:
                rec["year_diff"] = None
            venue_field = f.get("booktitle") or f.get("journal") or ""
            ct = (msg.get("container-title") or [""])[0]
            if venue_field and ct:
                rec["venue_ratio"] = round(fuzz.token_set_ratio(
                    norm_text(venue_field), norm_text(ct)), 1)
        elif cr.status_code == 404:
            rec["crossref_found"] = False
    except Exception:
        pass

    return rec


def log_timeout() -> float:
    return 15.0


def collect(split: str, out_path: Path, workers: int = 8) -> list[dict]:
    entries = load_split(split)
    if out_path.exists():
        done = {}
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["bibtex_key"]] = r
        print(f"resume: {len(done)} cached", flush=True)
    else:
        done = {}

    todo = [e for e in entries if e.bibtex_key not in done]
    print(f"{split}: {len(entries)} entries, {len(todo)} to probe", flush=True)

    t0 = time.time()
    with httpx.Client(headers={"User-Agent": UA}, follow_redirects=True,
                      limits=httpx.Limits(max_connections=workers * 2)) as client:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(probe, e, client): e for e in todo}
            for i, fut in enumerate(as_completed(futs), 1):
                rec = fut.result()
                done[rec["bibtex_key"]] = rec
                if i % 50 == 0:
                    _flush(entries, done, out_path)
                    print(f"  {i}/{len(todo)} done in {time.time()-t0:.0f}s", flush=True)

    rows = _flush(entries, done, out_path)
    print(f"wrote {len(rows)} rows -> {out_path}", flush=True)
    return rows


def _flush(entries, done, out_path):
    rows = [done[e.bibtex_key] for e in entries if e.bibtex_key in done]
    out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows),
                        encoding="utf-8")
    return rows


if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "dev_public"
    out = WORK / f"features_{split}.jsonl"
    collect(split, out)
