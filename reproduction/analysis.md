## 1. Ablation (dev / test)

| 系统 | split | DR | FPR | F1 | twF1 | MCC | ECE |
|---|---|---|---|---|---|---|---|
| DOI-only(基线) | dev_public | 0.117 | 0.000 | 0.209 | 0.126 | 0.236 | 0.132 |
| DOI-only(基线) | test_public | 0.110 | 0.000 | 0.199 | 0.115 | 0.207 | 0.188 |
| DCV 无预筛 | dev_public | 0.134 | 0.000 | 0.237 | 0.189 | 0.255 | 0.072 |
| DCV 无预筛 | test_public | 0.099 | 0.000 | 0.180 | 0.138 | 0.196 | 0.136 |
| DCV 全量 | dev_public | 0.175 | 0.000 | 0.298 | 0.221 | 0.294 | 0.067 |
| DCV 全量 | test_public | 0.150 | 0.000 | 0.261 | 0.181 | 0.245 | 0.124 |

## 2. Per-type detection (test_public)

| 类型 | 数量 | DOI-only DR | DCV DR | 差值 |
|---|---|---|---|---|
| valid | 299 | 0.000 | 0.000 | +0.000 |
| plausible_fabrication | 68 | 0.029 | 0.029 | +0.000 |
| swapped_authors | 63 | 0.032 | 0.143 | +0.111 |
| arxiv_version_mismatch | 46 | 0.022 | 0.065 | +0.043 |
| near_miss_title | 40 | 0.000 | 0.000 | +0.000 |
| nonexistent_venue | 37 | 0.000 | 0.000 | +0.000 |
| wrong_venue | 35 | 0.000 | 0.000 | +0.000 |
| placeholder_authors | 33 | 0.000 | 0.091 | +0.091 |
| hybrid_fabrication | 32 | 0.000 | 0.062 | +0.062 |
| partial_author_list | 32 | 0.000 | 0.031 | +0.031 |
| preprint_as_published | 30 | 0.000 | 0.000 | +0.000 |
| fabricated_doi | 29 | 0.828 | 0.828 | +0.000 |
| future_date | 29 | 1.000 | 1.000 | +0.000 |
| merged_citation | 29 | 0.000 | 0.069 | +0.069 |
| chimeric_title | 23 | 0.000 | 0.174 | +0.174 |

## 3. Title-threshold sweep (author 0.25, year 1)

| title 阈值 | dev DR | dev FPR | test DR | test FPR |
|---|---|---|---|---|
| 50 | 0.134 | 0.000 | 0.099 | 0.000 |
| 60 | 0.134 | 0.000 | 0.099 | 0.000 |
| 70 | 0.134 | 0.000 | 0.099 | 0.000 |
| 80 | 0.134 | 0.000 | 0.099 | 0.000 |
| 85 | 0.134 | 0.000 | 0.099 | 0.000 |
| 90 | 0.134 | 0.000 | 0.099 | 0.000 |
| 95 | 0.134 | 0.000 | 0.099 | 0.000 |

## 4. Missed hallucinations on test (sample)

| 类型 | 标题片段 | DOI | DOI 解析 | CR 命中 | 标题比 | 作者重合 |
|---|---|---|---|---|---|---|
| future_date | simpleKT: A Simple But Tough-to-Be | — | None | False | None | None |
| partial_author_list | Matching Is Not Enough: A Two-Stag | 10.1109/CVPR52729.2023.007 | None | True | 100.0 | 1.0 |
| preprint_as_published | Verifiability and Predictability:  | 10.1109/CVPR46437.2021.010 | None | False | None | None |
| placeholder_authors | Contrastive Behavioral Similarity  | — | None | False | None | None |
| fabricated_doi | Lifelong and Continual Learning Di | 10.77770/7dq9gn6qp3 | None | False | None | None |
| swapped_authors | Expectation maximization pseudo la | — | None | False | None | None |
| plausible_fabrication | Maskgpt: Uniform denoising diffusi | — | None | False | None | None |
| chimeric_title | Curriculum Learning for Complex Ta | — | None | False | None | None |
| arxiv_version_mismatch | Few-Shot Backdoor Attacks on Visua | — | None | False | None | None |
| merged_citation | Characteristic Circuits | — | None | False | None | None |
| nonexistent_venue | StatEcoNet: Statistical Ecology Ne | 10.1609/AAAI.V35I1.16129 | True | False | None | None |
| wrong_venue | Data-Driven Multimodal Patrol Plan | 10.1609/AAAI.V35I17.17792 | True | True | 100.0 | 1.0 |
| near_miss_title | Structural Multiplane Visual: Brid | 10.1109/CVPR52729.2023.016 | None | False | None | None |
| hybrid_fabrication | Enhanced Instance Perception as Ob | 10.1109/CVPR52729.2023.014 | None | False | None | None |

## 5. Source coverage and cost

- dev: n=1119, 有 DOI 554 (49.5%), Crossref 命中 265 (23.7%), DOI 不解析 42, 不确定 749
- test: n=825, 有 DOI 379 (45.9%), Crossref 命中 167 (20.2%), DOI 不解析 29, 不确定 573