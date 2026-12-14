# Resumen del store de MLflow (trazabilidad de los experimentos)

**Generado el:** 2026-08-17 · **Generado por:** `research/ml/export_mlruns_summary.py`
**Corrección:** F2 de `research/docs/bitacora-correcciones-2026-08-17.md`

`research/mlruns/` no se versiona (binarios pesados y regenerables), así que este extracto es la evidencia citable de que cada cifra de la tesis tiene un run detrás. El detalle completo —todas las métricas y todos los parámetros— está en [`mlruns_summary.csv`](mlruns_summary.csv).

**Total: 61 runs** en 3 experimentos.

---

## ato-detection — 40 runs

| Run | Inicio (UTC) | Estado | auc_roc | auprc | f1 | precision | recall | recall_at_fpr_1pct |
|---|---|---|---|---|---|---|---|---|
| xgboost | 2026-06-01T16:07:04+00:00 | FINISHED | 0,8575 | 0,2404 | 0,2981 | 0,2541 | 0,3605 | 0,2791 |
| xgboost | 2026-06-01T16:12:19+00:00 | FINISHED | 0,8575 | 0,2404 | 0,2981 | 0,2541 | 0,3605 | 0,2791 |
| autoencoder | 2026-06-01T16:12:23+00:00 | FINISHED | 0,8593 | 0,2295 | 0,3025 | 0,5455 | 0,2093 | 0,2442 |
| lstm | 2026-06-01T16:12:31+00:00 | FINISHED | 0,8696 | 0,1735 | 0,1141 | 0,0611 | 0,8553 | 0,1842 |
| xgboost | 2026-06-01T21:10:50+00:00 | FINISHED | 0,7048 | 0,1945 | 0,2821 | 0,1849 | 0,5952 | 0,0168 |
| autoencoder | 2026-06-01T21:11:09+00:00 | FINISHED | 0,4388 | 0,0907 | 0,0000 | 0,0000 | 0,0000 | 0,0050 |
| lstm | 2026-06-01T21:13:11+00:00 | FINISHED | 0,5999 | 0,1161 | 0,1670 | 0,1582 | 0,1768 | 0,0229 |
| export-served-model | 2026-06-01T21:44:06+00:00 | FINISHED | 0,8434 | 0,2588 | 0,2333 | 0,1499 | 0,5259 | 0,3103 |
| xgboost | 2026-06-01T22:55:34+00:00 | FINISHED | 0,8575 | 0,2404 | 0,2981 | 0,2541 | 0,3605 | 0,2791 |
| autoencoder | 2026-06-01T22:55:49+00:00 | FINISHED | 0,8593 | 0,2295 | 0,3025 | 0,5455 | 0,2093 | 0,2442 |
| lstm | 2026-06-01T22:56:03+00:00 | FINISHED | 0,8696 | 0,1735 | 0,1141 | 0,0611 | 0,8553 | 0,1842 |
| export-served-model | 2026-06-07T09:10:17+00:00 | FINISHED | 0,6953 | 0,2103 | 0,2988 | 0,1968 | 0,6200 | 0,0171 |
| xgboost | 2026-06-07T09:23:01+00:00 | FINISHED | 0,6988 | 0,1973 | 0,2075 | 0,1176 | 0,8791 | 0,0228 |
| autoencoder | 2026-06-07T09:24:27+00:00 | FINISHED | 0,5640 | 0,1088 | 0,0004 | 0,2500 | 0,0002 | 0,0029 |
| lstm | 2026-06-07T09:25:56+00:00 | FINISHED | 0,6403 | 0,1238 | 0,1996 | 0,1275 | 0,4593 | 0,0250 |
| xgboost | 2026-08-15T08:23:35+00:00 | FINISHED | 0,7232 | 0,1938 | 0,2189 | 0,1263 | 0,8202 | 0,0183 |
| autoencoder | 2026-08-15T08:26:44+00:00 | FINISHED | 0,5250 | 0,0913 | 0,0000 | 0,0000 | 0,0000 | 0,0023 |
| lstm | 2026-08-15T08:29:08+00:00 | FINISHED | 0,7319 | 0,2196 | 0,2848 | 0,1869 | 0,5981 | 0,0509 |
| xgboost | 2026-08-15T08:35:09+00:00 | RUNNING | — | — | — | — | — | — |
| xgboost | 2026-08-15T13:59:21+00:00 | FINISHED | 0,7246 | 0,1943 | 0,2822 | 0,1830 | 0,6160 | 0,0183 |
| autoencoder | 2026-08-15T14:03:11+00:00 | FINISHED | 0,5250 | 0,0913 | 0,0000 | 0,0000 | 0,0000 | 0,0023 |
| lstm | 2026-08-15T14:05:18+00:00 | FINISHED | 0,7319 | 0,2196 | 0,2848 | 0,1869 | 0,5981 | 0,0509 |
| xgboost | 2026-08-15T14:09:09+00:00 | FINISHED | 0,8957 | 0,4868 | 0,4906 | 0,3495 | 0,8227 | 0,1991 |
| autoencoder | 2026-08-15T14:15:24+00:00 | FINISHED | 0,5122 | 0,0903 | 0,0000 | 0,0000 | 0,0000 | 0,0021 |
| lstm | 2026-08-15T14:18:05+00:00 | FINISHED | 0,8119 | 0,2533 | 0,3531 | 0,3030 | 0,4231 | 0,0428 |
| xgboost | 2026-08-15T14:23:48+00:00 | FINISHED | 0,8899 | 0,4636 | 0,4535 | 0,3095 | 0,8479 | 0,1901 |
| xgboost | 2026-08-15T14:26:12+00:00 | FINISHED | 0,8610 | 0,3882 | 0,4520 | 0,3155 | 0,7965 | 0,1205 |
| export-served-model | 2026-08-15T14:30:19+00:00 | FINISHED | 0,7237 | 0,1950 | 0,2823 | 0,1850 | 0,5958 | 0,0418 |
| export-served-model | 2026-08-15T14:32:01+00:00 | FINISHED | 0,7223 | 0,1951 | 0,2748 | 0,1767 | 0,6178 | 0,0183 |
| export-served-model | 2026-08-15T14:51:54+00:00 | FINISHED | 0,8727 | 0,4511 | 0,4652 | 0,3122 | 0,9120 | 0,1670 |
| xgboost | 2026-08-15T14:55:23+00:00 | FINISHED | 0,8906 | 0,4846 | 0,4748 | 0,3295 | 0,8493 | 0,2093 |
| autoencoder | 2026-08-15T14:58:54+00:00 | FINISHED | 0,5237 | 0,0902 | 0,0000 | 0,0000 | 0,0000 | 0,0027 |
| lstm | 2026-08-15T15:00:48+00:00 | FINISHED | 0,8174 | 0,2542 | 0,3684 | 0,2889 | 0,5083 | 0,0403 |
| export-served-model | 2026-08-17T05:41:08+00:00 | FINISHED | 0,8982 | 0,4984 | 0,4791 | 0,3298 | 0,8757 | 0,2134 |
| export-served-model | 2026-08-17T05:43:14+00:00 | FINISHED | 0,8926 | 0,4893 | 0,4783 | 0,3334 | 0,8464 | 0,1968 |
| export-served-model | 2026-08-17T05:45:08+00:00 | FINISHED | 0,7237 | 0,1950 | 0,2823 | 0,1850 | 0,5958 | 0,0418 |
| export-served-model | 2026-08-17T05:47:31+00:00 | FINISHED | 0,7235 | 0,1951 | 0,2815 | 0,1843 | 0,5960 | 0,0418 |
| export-served-model | 2026-08-17T06:15:21+00:00 | FINISHED | 0,8057 | 0,2121 | 0,2553 | 0,2000 | 0,3529 | 0,2353 |
| export-served-model | 2026-08-17T06:15:26+00:00 | FINISHED | 0,8342 | 0,2250 | 0,2727 | 0,2222 | 0,3529 | 0,2941 |
| xgboost | 2026-08-17T16:42:30+00:00 | FINISHED | 0,8206 | 0,4364 | 0,4118 | 0,4118 | 0,4118 | 0,3529 |

## ato-drift — 19 runs

| Run | Inicio (UTC) | Estado | adaptive_auprc | max_post_drift_auprc | n_retrains | post_drift_adaptive_auprc | post_drift_static_auprc | post_retrain_adaptive_auprc |
|---|---|---|---|---|---|---|---|---|
| static-vs-adaptive | 2026-06-01T20:39:05+00:00 | FINISHED | 0,2479 | — | 1,0000 | 0,2107 | 0,0352 | — |
| static-vs-adaptive | 2026-06-01T20:41:20+00:00 | FINISHED | 0,7614 | — | 1,0000 | 0,4780 | 0,0352 | — |
| static-vs-adaptive | 2026-06-01T20:43:49+00:00 | FINISHED | 0,7901 | — | 1,0000 | 0,3960 | 0,0352 | 0,7133 |
| static-vs-adaptive | 2026-06-01T22:07:43+00:00 | FINISHED | 0,7901 | — | 1,0000 | 0,3960 | 0,0352 | 0,7133 |
| static-vs-adaptive | 2026-08-15T07:29:48+00:00 | FINISHED | 0,7901 | 0,7901 | 1,0000 | 0,3960 | 0,0352 | 0,7133 |
| static-vs-adaptive | 2026-08-15T07:55:14+00:00 | FINISHED | 0,7035 | 0,8880 | 1,0000 | 0,5584 | 0,2481 | 0,7668 |
| static-vs-adaptive-independent-s42 | 2026-08-17T16:27:14+00:00 | FINISHED | 0,7480 | 0,7582 | 1,0000 | 0,4346 | 0,0352 | 0,7019 |
| static-vs-adaptive-independent-s7 | 2026-08-17T16:27:16+00:00 | FINISHED | 0,0370 | 0,0602 | 1,0000 | 0,0424 | 0,0417 | 0,0424 |
| static-vs-adaptive-independent-s2026 | 2026-08-17T16:27:18+00:00 | FINISHED | 0,7531 | 0,7531 | 1,0000 | 0,4660 | 0,1538 | 0,6602 |
| static-vs-adaptive-sign_flip-s42 | 2026-08-17T16:27:20+00:00 | FINISHED | 0,7035 | 0,8880 | 1,0000 | 0,5584 | 0,2481 | 0,7668 |
| static-vs-adaptive-sign_flip-s7 | 2026-08-17T16:27:23+00:00 | FINISHED | 0,5485 | 0,5499 | 1,0000 | 0,4481 | 0,3768 | 0,5303 |
| static-vs-adaptive-sign_flip-s2026 | 2026-08-17T16:27:25+00:00 | FINISHED | 0,6490 | 0,6933 | 1,0000 | 0,4849 | 0,3656 | 0,6237 |
| static-vs-adaptive-independent-s42 | 2026-08-17T16:29:34+00:00 | FINISHED | 0,7480 | 0,7582 | 1,0000 | 0,4346 | 0,0352 | 0,7019 |
| static-vs-adaptive-independent-s7 | 2026-08-17T16:29:36+00:00 | FINISHED | 0,0370 | 0,0602 | 1,0000 | 0,0424 | 0,0417 | 0,0424 |
| static-vs-adaptive-independent-s2026 | 2026-08-17T16:29:37+00:00 | FINISHED | 0,7531 | 0,7531 | 1,0000 | 0,4660 | 0,1538 | 0,6602 |
| static-vs-adaptive-sign_flip-s42 | 2026-08-17T16:29:39+00:00 | FINISHED | 0,7035 | 0,8880 | 1,0000 | 0,5584 | 0,2481 | 0,7668 |
| static-vs-adaptive-sign_flip-s7 | 2026-08-17T16:29:41+00:00 | FINISHED | 0,5485 | 0,5499 | 1,0000 | 0,4481 | 0,3768 | 0,5303 |
| static-vs-adaptive-sign_flip-s2026 | 2026-08-17T16:29:43+00:00 | FINISHED | 0,6490 | 0,6933 | 1,0000 | 0,4849 | 0,3656 | 0,6237 |
| static-vs-adaptive | 2026-08-17T17:07:01+00:00 | FINISHED | 0,5281 | 0,5281 | 0,0000 | 0,3839 | 0,3839 | nan |

Otras métricas de este experimento, solo en el CSV: pre_drift_auprc, recovery_time_events, static_auprc, tr_events.

## runtime-retraining — 2 runs

| Run | Inicio (UTC) | Estado | adaptation_minutes | challenger_auc | champion_auc | n_feedback | promoted |
|---|---|---|---|---|---|---|---|
| drift-20260817T165845Z | 2026-08-17T16:58:52+00:00 | FINISHED | — | 0,5109 | 0,5462 | 1362,0000 | 0,0000 |
| xgboost-feedback-3362ev-20260817165921 | 2026-08-17T16:59:21+00:00 | FINISHED | 0,0118 | 0,9989 | 0,4789 | 3362,0000 | 1,0000 |
