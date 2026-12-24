# 复现包说明：HALLMARK + DCV

本目录是课程论文《文献真实性校验与证据对齐：复现、分析与轻量改进》的可复现材料。
脚本默认读写本目录（`Path(__file__).parent`）；如需指定数据/结果目录，设置环境变量 `DCV_WORK`。

## 1. 组成

| 文件 | 作用 |
|---|---|
| `dcv.py` | DCV 证据采集：对每条条目做 DOI 解析 + Crossref 元数据抓取，结果写入 `features_<split>.jsonl`（支持断点续跑） |
| `dcv_eval.py` | 阈值网格搜索（仅 dev）、预测导出、与 HALLMARK 预筛层合并，输出 `pred_dcv_*.jsonl` |
| `analyze2.py` | 理由分布、条件化检出率、参数敏感性、漏检样例、覆盖统计，输出 `analysis2.md` |
| `features_dev_public.jsonl`, `features_test_public.jsonl` | 证据缓存（每行一条条目的解析状态与三项比对信号） |
| `pred_dcv_dev_public.jsonl`, `pred_dcv_test_public.jsonl` | DCV 预测（无预筛） |
| `pred_dcv_ps_dev_public.jsonl`, `pred_dcv_ps_test_public.jsonl` | DCV 预测（与 HALLMARK 预筛合并） |
| `pred_doi_dev.jsonl`, `pred_doi_test.jsonl` | DOI-only 基线预测（由 HALLMARK CLI 产出） |
| `res_*.json` | HALLMARK 官方 `evaluate` 的评测结果 |
| `log_doi_dev.txt`, `log_doi_test.txt` | 基线运行日志 |

## 2. 环境

- Windows 11，Python 3.13
- 官方仓库：`git clone https://github.com/rpatrik96/hallmark`（v1.2 数据随仓库分发）
- 依赖：`pip install bibtexparser rapidfuzz httpx==0.27.2 requests-cache`
- 环境变量：`PYTHONUTF8=1`（Windows 默认 GBK 会让数据加载报 UnicodeDecodeError）

> 注意：`pyproject.toml` 只要求 `httpx>=0.24`，但 0.29 下 `Response.url` 在未绑定请求时抛异常，
> 会让 DOI 检查在第一条记录上崩溃。复现时固定 `httpx==0.27.2`。

## 3. 运行步骤

```powershell
# 0) 准备
set PYTHONPATH=<hallmark 仓库路径>
set PYTHONUTF8=1

# 1) DOI-only 基线（约 11 分钟 / 1,119 条）
python -m hallmark.cli evaluate --split dev_public --baseline doi_only `
  --workers 8 --checkpoint-dir ckpt_doi_dev `
  --save-predictions pred_doi_dev.jsonl --output res_doi_dev.json

# 2) DCV 证据采集（约 1 分钟 / 1,119 条，8 线程）
python dcv.py dev_public
python dcv.py test_public

# 3) 阈值选择 + 预测导出
python dcv_eval.py

# 4) 官方评测
python -m hallmark.cli evaluate --split dev_public `
  --predictions pred_dcv_ps_dev_public.jsonl --tool-name dcv --output res_dcv_dev.json
python -m hallmark.cli evaluate --split test_public `
  --predictions pred_dcv_ps_test_public.jsonl --tool-name dcv --output res_dcv_test.json

# 5) 分析
python analyze2.py
```

## 4. 主要结果

| 系统 | dev DR | dev FPR | dev F1 | dev MCC | test DR | test F1 | test MCC |
|---|---|---|---|---|---|---|---|
| DOI-only（本地） | 0.117 | 0.000 | 0.209 | 0.236 | 0.110 | 0.199 | 0.207 |
| DCV（无预筛） | 0.134 | 0.000 | 0.237 | 0.255 | 0.099 | 0.180 | 0.196 |
| DCV（含预筛） | 0.175 | 0.000 | 0.298 | 0.294 | 0.150 | 0.261 | 0.245 |
| DOI-only（原论文 dev） | 0.218 | 0.043 | 0.347 | 0.253 | — | — | — |

## 5. 数据与许可

HALLMARK 数据来自官方仓库（MIT 许可）。Crossref 元数据通过公开 REST API 实时获取，
未在本目录中保存原文，仅保存判定所需的比对信号与判定结果。
