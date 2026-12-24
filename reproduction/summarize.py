# -*- coding: utf-8 -*-
import json
import glob
import os

WORK = os.environ.get("DCV_WORK", os.path.dirname(os.path.abspath(__file__)))
rows = []
for f in sorted(glob.glob(os.path.join(WORK, "res_*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    rows.append((os.path.basename(f), d.get("tool_name", ""), d.get("split_name", ""),
                 d["detection_rate"], d["false_positive_rate"], d["f1_hallucination"],
                 d["tier_weighted_f1"], d["mcc"], d["ece"], d.get("num_evaluated")))
print(f"{'file':32s} {'split':12s} {'DR':>6s} {'FPR':>6s} {'F1':>6s} {'twF1':>6s} {'MCC':>6s} {'ECE':>6s} {'n':>5s}")
for r in rows:
    print(f"{r[0]:32s} {r[2]:12s} {r[3]:6.3f} {r[4]:6.3f} {r[5]:6.3f} {r[6]:6.3f} {r[7]:6.3f} {r[8]:6.3f} {r[9]:5d}")
