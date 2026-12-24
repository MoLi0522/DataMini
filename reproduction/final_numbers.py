# -*- coding: utf-8 -*-
"""Final numbers collected for the paper (source of truth for the text)."""
import json
import os
from pathlib import Path

W = Path(os.environ.get("DCV_WORK", str(Path(__file__).resolve().parent)))
def r(name):
    return json.load(open(W / name, encoding="utf-8"))

doi_dev, doi_test = r("res_doi_dev.json"), r("res_doi_test.json")
dcv_dev, dcv_test = r("res_pred_dcv_dev_public.json"), r("res_pred_dcv_test_public.json")
dcvp_dev, dcvp_test = r("res_pred_dcv_ps_dev_public.json"), r("res_pred_dcv_ps_test_public.json")

rows = [("DOI-only（本地复现，含预筛）", doi_dev, doi_test),
        ("DCV（无预筛）", dcv_dev, dcv_test),
        ("DCV（含预筛）", dcvp_dev, dcvp_test)]
for name, a, b in rows:
    print(f"{name:28s} dev DR={a['detection_rate']:.3f} FPR={a['false_positive_rate']:.3f} "
          f"F1={a['f1_hallucination']:.3f} twF1={a['tier_weighted_f1']:.3f} MCC={a['mcc']:.3f} ECE={a['ece']:.3f} | "
          f"test DR={b['detection_rate']:.3f} FPR={b['false_positive_rate']:.3f} F1={b['f1_hallucination']:.3f} "
          f"twF1={b['tier_weighted_f1']:.3f} MCC={b['mcc']:.3f} ECE={b['ece']:.3f}")

print("\npaper reference (README table, dev_public): DOI-only DR .218 FPR .043 F1 .347 MCC .253 TW-F1 .268 ECE .082")
print("cascade_db_diagnosis (dev): DR .996 FPR .108 F1 .947")

print("\nper-tier DCV+ps dev:", {k: round(v['detection_rate'], 3) for k, v in dcvp_dev['per_tier_metrics'].items()})
print("per-tier DCV+ps test:", {k: round(v['detection_rate'], 3) for k, v in dcvp_test['per_tier_metrics'].items()})
print("mean api calls DCV?", dcvp_dev.get("mean_api_calls"), "coverage", dcvp_dev.get("coverage"))
