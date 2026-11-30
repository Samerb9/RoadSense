# EDA (Phase 2, C3)

**Question:** what do the features look like per class, and which preparation decisions do they support?
**Answer:** hits stand apart from normal road on almost every motion feature (best single-feature AUC 0.859), but potholes and bumps look alike (best 0.622). The features are right-skewed (log1p fixes most), several pairs are almost duplicates (compact set), and the outliers are the hits (kept).

## Skewness (fig7)
|              |   skew |   skew_after_log1p |
|:-------------|-------:|-------------------:|
| v_e_0_3      |   6.63 |               1.23 |
| v_e_10_25    |   5.33 |              -0.01 |
| v_e_3_10     |   4.79 |               0.76 |
| v_kurt       |   4.22 |             nan    |
| gyro_std     |   2.64 |               2.3  |
| h_max        |   2.39 |               0.69 |
| gyro_max     |   2.35 |               1.49 |
| h_std        |   2.33 |               1.37 |
| v_max        |   2.27 |               0.91 |
| v_jerk_max   |   2.26 |              -0.02 |
| v_absmax     |   1.96 |               0.77 |
| v_std        |   1.5  |               0.83 |
| peak_gap_s   |   0.75 |             nan    |
| v_skew       |   0.17 |             nan    |
| v_first_sign |   0.08 |             nan    |
| v_min        |  -1.82 |             nan    |

## Outliers (share of windows with at least one outlying feature; fig3)
|            |   any |Z|>3 |   any IQR outlier |
|:-----------|------------:|------------------:|
| normal     |       0.05  |             0.188 |
| speed_bump |       0.326 |             0.722 |
| pothole    |       0.26  |             0.76  |
| all        |       0.087 |             0.268 |

Most hit windows are outliers, so removing outliers (a C3 option) would delete the potholes: **outliers are kept**.

## Single-feature ROC AUC (fig2)
|              |   hit_vs_normal |   pothole_vs_bump |
|:-------------|----------------:|------------------:|
| v_absmax     |           0.859 |             0.56  |
| v_max        |           0.846 |             0.535 |
| h_std        |           0.838 |             0.516 |
| v_min        |           0.828 |             0.572 |
| h_max        |           0.828 |             0.531 |
| v_e_0_3      |           0.819 |             0.545 |
| v_std        |           0.817 |             0.578 |
| gyro_std     |           0.804 |             0.567 |
| v_e_3_10     |           0.794 |             0.527 |
| gyro_max     |           0.794 |             0.569 |
| v_kurt       |           0.734 |             0.517 |
| v_jerk_max   |           0.731 |             0.611 |
| v_e_10_25    |           0.635 |             0.622 |
| peak_gap_s   |           0.597 |             0.524 |
| v_skew       |           0.573 |             0.54  |
| v_first_sign |           0.515 |             0.524 |

## Correlated pairs |r| ≥ 0.85 (fig4)
- h_std – h_max: 0.97
- gyro_std – gyro_max: 0.967
- v_max – v_absmax: 0.941
- v_min – v_absmax: -0.93
- v_std – v_absmax: 0.912
- v_std – v_max: 0.895
- v_std – v_min: -0.891
- h_std – gyro_std: 0.867
- v_absmax – v_jerk_max: 0.863

→ the compact set drops `h_max`, `gyro_max`, `v_max`.

## Median per class
|              |   normal |   speed_bump |   pothole |
|:-------------|---------:|-------------:|----------:|
| v_std        |    0.542 |        0.851 |     0.791 |
| v_max        |    1.412 |        2.432 |     2.356 |
| v_min        |   -1.416 |       -2.38  |    -2.25  |
| v_absmax     |    1.547 |        2.742 |     2.544 |
| v_kurt       |   -0.002 |        0.664 |     0.829 |
| v_skew       |   -0.007 |        0.049 |     0.097 |
| v_jerk_max   |  103.348 |      159.246 |   134.461 |
| v_first_sign |   -1     |       -1     |    -1     |
| v_e_0_3      |    1.84  |        7.459 |     9.639 |
| v_e_3_10     |    4.221 |        9.254 |     8.516 |
| v_e_10_25    |   10.835 |       18.798 |    11.642 |
| peak_gap_s   |    0.8   |        0.61  |     0.62  |
| h_std        |    0.48  |        0.789 |     0.793 |
| h_max        |    2.755 |        4.477 |     4.323 |
| gyro_std     |    0.061 |        0.105 |     0.094 |
| gyro_max     |    0.37  |        0.628 |     0.565 |

## Dimensionality (fig6)
16 features for 4,751 windows is low-dimensional. PCA: PC1 + PC2 explain 67 % of the variance; 8 components are needed for 95 %. In the PCA picture the hits sit toward high PC1 (stronger motion) but overlap the normal cloud; even LDA, which uses the labels, separates potholes from bumps only partly.

## Figures
fig1 counts · fig2 violins · fig3 box plots · fig4 correlation · fig5 pair plot · fig6 PCA/LDA · fig7 skewness

## What we learned
1. Use macro-F1 and class weights (85.5 % normal).
2. log1p then standardize for distance and gradient models; trees need neither.
3. Keep outliers; drop one feature of each near-duplicate pair in the compact set.
4. Expect most errors between pothole and bump.
