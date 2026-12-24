## A. 判定理由分布与命中（title85/author0.25/year1）

- dev: DR=0.134 FPR=0.000 TP=83 FP=0; 理由分布={'no_doi': 565, 'no_crossref': 190, 'doi_indeterminate': 184, 'agree': 97, 'author': 19, 'doi_dead': 42, 'year': 8, 'title': 14}
- test: DR=0.099 FPR=0.000 TP=52 FP=0; 理由分布={'no_doi': 446, 'doi_indeterminate': 127, 'title': 11, 'agree': 68, 'no_crossref': 132, 'doi_dead': 29, 'year': 3, 'author': 9}

## B. 仅在 Crossref 有记录的条目上（use_meta）

- dev: n=265 (pos=122) DR=0.336 FPR=0.000
- test: n=167 (pos=90) DR=0.256 FPR=0.000

## C. author 阈值扫描（title85, year1）

| t_author | dev DR | dev FPR | test DR | test FPR |
|---|---|---|---|---|
| 0.0 | 0.104 | 0.000 | 0.082 | 0.000 |
| 0.15 | 0.134 | 0.000 | 0.099 | 0.000 |
| 0.25 | 0.134 | 0.000 | 0.099 | 0.000 |
| 0.34 | 0.134 | 0.002 | 0.099 | 0.000 |
| 0.5 | 0.134 | 0.002 | 0.103 | 0.000 |
| 0.75 | 0.134 | 0.014 | 0.105 | 0.003 |
| 0.9 | 0.134 | 0.022 | 0.105 | 0.013 |

## D. year 容差扫描（title85, author0.25）

| t_year | dev DR | dev FPR | test DR | test FPR |
|---|---|---|---|---|
| 0 | 0.136 | 0.008 | 0.106 | 0.007 |
| 1 | 0.134 | 0.000 | 0.099 | 0.000 |
| 2 | 0.133 | 0.000 | 0.099 | 0.000 |
| 3 | 0.131 | 0.000 | 0.099 | 0.000 |
| 5 | 0.129 | 0.000 | 0.099 | 0.000 |

## E. title 阈值扫描（author0.25, year1）

| t_title | dev DR | dev FPR | test DR | test FPR |
|---|---|---|---|---|
| 40 | 0.131 | 0.000 | 0.099 | 0.000 |
| 50 | 0.134 | 0.000 | 0.099 | 0.000 |
| 60 | 0.134 | 0.000 | 0.099 | 0.000 |
| 70 | 0.134 | 0.000 | 0.099 | 0.000 |
| 80 | 0.134 | 0.000 | 0.099 | 0.000 |
| 85 | 0.134 | 0.000 | 0.099 | 0.000 |
| 90 | 0.134 | 0.000 | 0.099 | 0.000 |
| 95 | 0.134 | 0.000 | 0.099 | 0.000 |

## F. 漏检样例（test，按类型去重）

| 类型 | 标题片段 | 有DOI | DOI状态 | Crossref | 标题比 | 作者重合 | 年差 |
|---|---|---|---|---|---|---|---|
| future_date | simpleKT: A Simple But Tough-t | False | None | False | None | None | None |
| partial_author_list | Matching Is Not Enough: A Two- | True | None | True | 100.0 | 1.0 | 0 |
| preprint_as_published | Verifiability and Predictabili | True | None | False | None | None | None |
| placeholder_authors | Contrastive Behavioral Similar | False | None | False | None | None | None |
| fabricated_doi | Lifelong and Continual Learnin | True | None | False | None | None | None |
| swapped_authors | Expectation maximization pseud | False | None | False | None | None | None |
| plausible_fabrication | Maskgpt: Uniform denoising dif | False | None | False | None | None | None |
| chimeric_title | Curriculum Learning for Comple | False | None | False | None | None | None |
| arxiv_version_mismatch | Few-Shot Backdoor Attacks on V | False | None | False | None | None | None |
| merged_citation | Characteristic Circuits | False | None | False | None | None | None |
| nonexistent_venue | StatEcoNet: Statistical Ecolog | True | True | False | None | None | None |
| wrong_venue | Data-Driven Multimodal Patrol  | True | True | True | 100.0 | 1.0 | 0 |
| near_miss_title | Structural Multiplane Visual:  | True | None | False | None | None | None |
| hybrid_fabrication | Enhanced Instance Perception a | True | None | False | None | None | None |

## G. 覆盖与成本

- dev: n=1119; 有DOI 554 (49.5%); 解析成功 328; 明确失效 42; 不确定 749 (66.9%); Crossref 命中 265 (23.7%)
- test: n=825; 有DOI 379 (45.9%); 解析成功 223; 明确失效 29; 不确定 573 (69.5%); Crossref 命中 167 (20.2%)