# DataMini — 引用幻觉检测：HALLMARK 代码复现与 DCV 改进

数据挖掘（2026）课程 Project 的**代码与结果**仓库：HALLMARK 基准的复现与轻量改进（DCV）。课程论文、调研报告等文档不在本仓库中。

## 一、内容概览

| 阶段 | 内容 | 位置 |
|---|---|---|
| 代码复现 | 跑通 **HALLMARK**（arXiv:2607.18360）v1.2 基准与 DOI-only 基线 | `reproduction/` |
| 选做改进 | 提出 **DCV**：在 DOI 解析之后再查一次 Crossref，用标题相似度 / 作者姓氏重合率 / 年份差做交叉核验 | `reproduction/dcv.py`、`dcv_eval.py` |

## 二、复现对象与改进方法

**复现对象**：HALLMARK —— 引用幻觉检测基准。论文：*HALLMARK: How to Diagnose LLM Citation Verifiers and When to Deploy Them*（arXiv:2607.18360，2026）。官方仓库：`https://github.com/rpatrik96/hallmark`（v1.2 数据随仓库分发，MIT 许可）。

**基准数据**：`dev_public` 1,119 条（真实 501 / 虚构 618）、`test_public` 825 条（真实 299 / 虚构 526），覆盖 14 种引用幻觉类型、3 个难度层。

**基线 DOI-only**：检查条目 DOI 是否可解析（200 视为可达，404/410 视为失效，其余视为不确定），并叠加基准自带的预筛层（未来年份、占位作者等）。

**改进 DCV（DOI + Crossref Verifier）**：DOI 可达只说明编号注册过，不说明著录对得上。对带 DOI 的条目再向 Crossref 取一次权威记录，比对三项信号：

- 标题 token-set 相似度（rapidfuzz），阈值 85；
- 作者姓氏重合率（模糊匹配容忍缩写），阈值 0.25；
- 年份差，容差 1 年。

任一越过阈值即判虚构；证据不足时保守判真实并给低置信度。三个阈值仅在 `dev_public` 上以 MCC 为目标网格搜索选定，`test_public` 只评一次。

## 三、主要结果

| 系统 | split | DR | FPR | F1 | TW-F1 | MCC | ECE |
|---|---|---|---|---|---|---|---|
| DOI-only（本地复现） | dev | 0.117 | 0.000 | 0.209 | 0.126 | 0.236 | 0.132 |
| DOI-only（本地复现） | test | 0.110 | 0.000 | 0.199 | 0.115 | 0.207 | 0.188 |
| DCV（无预筛） | dev | 0.134 | 0.000 | 0.237 | 0.189 | 0.255 | 0.072 |
| DCV（无预筛） | test | 0.099 | 0.000 | 0.180 | 0.138 | 0.196 | 0.136 |
| **DCV（含预筛）** | dev | **0.175** | 0.000 | **0.298** | 0.221 | **0.294** | 0.067 |
| **DCV（含预筛）** | test | **0.150** | 0.000 | **0.261** | 0.181 | **0.245** | 0.124 |
| DOI-only（原论文表格） | dev | 0.218 | 0.043 | 0.347 | 0.268 | 0.253 | 0.082 |

要点：

- 不引入任何模型，检出率提升约五成（dev 0.117→0.175，test 0.110→0.150），误报率保持为 0；
- 消融：DOI 解析 → +Crossref 元数据核验 → +预筛，dev 上 0.068→0.134→0.175，test 上 0.055→0.099→0.150；
- 逐类型：新检出集中在 chimeric_title（0→17.4%）、swapped_authors（3.2→14.3%）、placeholder_authors（0→9.1%）；
- 结构性上限：仅 49.5% 条目带 DOI、66.9% 的 DOI 解析结果“不确定”、Crossref 命中率 23.7%；在取到 Crossref 记录的子集上，DCV 检出率可达 0.336（dev）/0.256（test）；
- 本地 DOI-only 数字与原论文表格不一致，原因是仓库代码把 DOI 语义从“非 200 即失效”改成了“只有 404/410 才失效”，且出版商对自动化 HEAD 频繁返回 202/403，论文中已做对照分析。

## 四、仓库结构

```
├── README.md
├── LICENSE
├── .gitignore
├── docs/                       # 本地文档，不纳入本仓库
└── reproduction/               # 复现代码与结果
    ├── README.md               # 复现步骤与环境说明
    ├── dcv.py                  # DCV 证据采集（DOI 解析 + Crossref 元数据）
    ├── dcv_eval.py             # 阈值选择、预测导出、与预筛层合并
    ├── analyze2.py             # 逐类型 / 阈值敏感性 / 错误分析
    ├── features_*.jsonl        # 每条条目的证据缓存（比对信号）
    ├── pred_*.jsonl            # 逐样本预测（DOI-only / DCV / DCV+预筛）
    ├── res_*.json              # HALLMARK 官方 evaluate 评测结果
    ├── analysis2.md            # 分析输出
    └── log_doi_*.txt           # 基线运行日志
```

## 五、快速复现

环境：Windows / Linux，Python 3.13，无需 GPU。

```bash
git clone https://github.com/rpatrik96/hallmark.git
pip install -e hallmark "httpx==0.27.2"

git clone https://github.com/MoLi0522/DataMini.git
cd DataMini/reproduction

# 1) DOI-only 基线
python -m hallmark.cli evaluate --split dev_public --baseline doi_only \
  --workers 8 --checkpoint-dir ckpt_doi_dev \
  --save-predictions pred_doi_dev.jsonl --output res_doi_dev.json

# 2) DCV 证据采集（约 1 分钟 / 1,119 条，8 线程）
python dcv.py dev_public
python dcv.py test_public

# 3) 阈值选择 + 预测导出（含预筛合并）
python dcv_eval.py

# 4) 官方评测
python -m hallmark.cli evaluate --split dev_public \
  --predictions pred_dcv_ps_dev_public.jsonl --tool-name dcv --output res_dcv_dev.json

# 5) 分析
python analyze2.py
```

注意事项（复现中实际踩到的两个坑）：

1. **必须设 `PYTHONUTF8=1`**：HALLMARK 的数据加载用默认编码打开 JSONL，中文 Windows 默认 GBK 会抛 `UnicodeDecodeError`。
2. **必须固定 `httpx==0.27.2`**：仓库只要求 `httpx>=0.24`，但 0.29 下 `Response.url` 在未绑定请求时抛异常，DOI 检查第一条就崩。

## 六、数据与许可

- 基准数据来自 HALLMARK 官方仓库（MIT License），未在本仓库重复分发，复现时随官方仓库获取。
- Crossref 元数据通过公开 REST API 实时获取；本仓库只保存判定所需的比对信号与判定结果，不保存第三方全文。
- 本仓库代码以 MIT License 发布。
