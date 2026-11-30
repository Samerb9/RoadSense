# E6: can unsupervised learning find the classes or the hits? (C5, C6)

**Answer:** no natural 3-group structure matches the labels (k = 3: ARI 0.075, NMI 0.108; 1 = perfect, 0 = chance). But "unusual" windows are often hits: a label-free distance-to-centroid score reaches hit-vs-normal AUC 0.748, well above chance but below the B1 rule (0.859) and below supervised logistic regression (0.879). It cannot tell potholes from bumps.

## U1 k-means (all windows, log1p + standardized)
| k | inertia | silhouette | Davies–Bouldin |
|---|---|---|---|
| 2 | 47975 | 0.382 | 1.16 |
| 3 | 39918 | 0.208 | 1.45 |
| 4 | 35728 | 0.190 | 1.54 |
| 5 | 33292 | 0.165 | 1.63 |
| 6 | 31657 | 0.167 | 1.81 |
| 7 | 30017 | 0.158 | 1.66 |
| 8 | 29057 | 0.142 | 1.68 |

k = 3 clusters vs true labels:
|   cluster |   normal |   pothole |   speed_bump |
|----------:|---------:|----------:|-------------:|
|         0 |      410 |        98 |          204 |
|         1 |     1801 |         4 |           13 |
|         2 |     1850 |       152 |          219 |

## DBSCAN (MinPts = 10, ε = 2.40 from the 10-nearest-neighbour distances)
1 cluster(s); noise = 5.3 % of windows: 2.9 % of normal, 15.0 % of pothole, 21.8 % of bump windows. Read as a hit detector, "noise" has precision 0.53 and recall 0.19.

## U2 label-free detector (leave-one-fold-out)
| score | hit-vs-normal ROC AUC | average precision (chance 0.145) |
|---|---|---|
| U2 all training windows | 0.748 | 0.338 |
| U2b normal training windows only | 0.735 | 0.339 |
| B1 rule score (v_absmax) | 0.859 | 0.450 |
| M2 logistic regression (supervised) | 0.879 | 0.484 |

Figures: fig_kmeans_k.png (elbow, silhouette), fig_dendrogram.png.
