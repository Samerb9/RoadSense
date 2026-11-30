# Error analysis of M2 Logistic regression (Phase 7)

**Question:** what does the model get wrong, and why?

## Error buckets per test fold
|                                        |   6 |   7 |   8 |   9 |   10 |   total |
|:---------------------------------------|----:|----:|----:|----:|-----:|--------:|
| missed pothole (pothole → normal)      |   8 |  14 |   1 |  10 |    3 |      36 |
| missed bump (bump → normal)            |  32 |  14 |  11 |  15 |   21 |      93 |
| pothole → bump                         |  31 |   7 |  19 |  18 |    7 |      82 |
| bump → pothole                         |  15 |  26 |  27 |  32 |   57 |     157 |
| false alarm (normal → pothole or bump) | 126 | 179 | 271 | 130 |   89 |     795 |

## Median features: mistakes vs correctly classified windows
|                                        |   v_absmax |   v_std |   h_std |   gyro_std |   v_e_0_3 |   v_e_10_25 |   v_jerk_max |   peak_gap_s |
|:---------------------------------------|-----------:|--------:|--------:|-----------:|----------:|------------:|-------------:|-------------:|
| correct normal                         |      1.43  |   0.504 |   0.447 |      0.056 |     1.452 |       9.833 |       96.485 |         0.86 |
| correct pothole                        |      2.425 |   0.725 |   0.774 |      0.088 |    14.123 |       8.161 |      113.919 |         0.56 |
| correct speed_bump                     |      3.592 |   1.03  |   1.068 |      0.15  |     9.239 |      36.481 |      223.162 |         0.61 |
| missed pothole (pothole → normal)      |      2.058 |   0.615 |   0.546 |      0.077 |     3.398 |      13.286 |      121.281 |         0.92 |
| missed bump (bump → normal)            |      1.986 |   0.62  |   0.579 |      0.078 |     2.261 |      15.796 |      133.698 |         0.68 |
| pothole → bump                         |      3.126 |   0.928 |   0.943 |      0.132 |     8.687 |      27.056 |      187.651 |         0.58 |
| bump → pothole                         |      2.599 |   0.846 |   0.767 |      0.087 |    14.233 |       9.684 |      118.538 |         0.6  |
| false alarm (normal → pothole or bump) |      2.736 |   0.852 |   0.79  |      0.105 |     9.151 |      21.597 |      162.751 |         0.66 |

## False alarms by how strong the normal window's jolt is (`v_absmax` quintiles of normal windows)
| v_absmax range (m/s²) | false-alarm share | false alarms | normal windows |
|---|---|---|---|
| 0.24–1.17 | 0.00 | 0 | 813 |
| 1.17–1.43 | 0.00 | 4 | 813 |
| 1.43–1.67 | 0.04 | 36 | 813 |
| 1.67–2.15 | 0.19 | 153 | 812 |
| 2.15–9.84 | 0.74 | 602 | 810 |

## The 10 most confident mistakes
|   row |   fold |   t_start | label      | pred       |   conf |   v_absmax |   v_std |   h_std |   gyro_std |
|------:|-------:|----------:|:-----------|:-----------|-------:|-----------:|--------:|--------:|-----------:|
|  2093 |      8 |    169.59 | pothole    | speed_bump |  0.853 |      5.678 |   1.449 |   1.556 |      0.283 |
|  4535 |     10 |    110.6  | normal     | speed_bump |  0.845 |      5.016 |   1.209 |   0.962 |      0.175 |
|  4531 |     10 |    108.6  | normal     | speed_bump |  0.842 |      5.016 |   1.259 |   0.795 |      0.174 |
|  4534 |     10 |    110.1  | normal     | speed_bump |  0.834 |      5.016 |   1.212 |   0.962 |      0.178 |
|  1423 |      7 |     52.59 | normal     | speed_bump |  0.833 |      4.457 |   0.93  |   0.895 |      0.159 |
|  1424 |      7 |     53.09 | normal     | speed_bump |  0.829 |      4.457 |   1.067 |   0.915 |      0.169 |
|  4532 |     10 |    109.1  | normal     | speed_bump |  0.827 |      5.016 |   1.25  |   0.947 |      0.18  |
|  1421 |      7 |     51.59 | normal     | speed_bump |  0.827 |      4.457 |   0.933 |   0.927 |      0.155 |
|  1422 |      7 |     52.09 | normal     | speed_bump |  0.827 |      4.457 |   0.934 |   0.882 |      0.157 |
|  3105 |      9 |    110.09 | speed_bump | normal     |  0.826 |      1.548 |   0.505 |   0.357 |      0.054 |

## Reading
1. **Missed potholes** (36) are weak jolts: median `v_absmax` 2.06 vs 2.42 for potholes found. Likely cause: shallow potholes, slow crossings, or a labelled window whose jolt is mild. Fix: more labelled data, speed information.
2. **False alarms** (795) are mostly the strongest normal windows: 74% of the top fifth by `v_absmax` are flagged vs 0% of the bottom fifth. They look like real jolts (median `v_absmax` 2.74): probably manholes, joints, rough patches or unlabelled potholes, which the data puts in `normal` (no "other event" class). The most confident false alarms come in runs of consecutive windows around one strong jolt (e.g. fold 10 at 108.6–110.6 s, `v_absmax` 5.0 m/s², stronger than the median bump), which points to unlabelled bumps or potholes rather than model mistakes. Fix: an "other event" label; better labels.
3. **Pothole ↔ bump** (82 + 157) is the main confusion between the two hit classes: the two classes have almost the same medians on every feature (EDA: best single-feature AUC 0.622). The features summarize *how strong* a jolt is, not its *shape over time* (down-then-up for a pothole, up-then-down for a bump), and `v_first_sign` was meant to capture this but carries almost no signal here. Fix: shape features from the raw signal (e.g. the order of the minimum and maximum, a 1-D CNN on the raw window).
