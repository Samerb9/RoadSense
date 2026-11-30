# E7: are the differences real? (C6)

**Answer:** see the rows. "Better" needs McNemar p < 0.05 **and** ≥ 4/5 fold wins; the bootstrap interval (resampling the 88 recording segments) must also exclude 0 to be convincing. Overlapping windows make McNemar p-values too small, so fold wins and the bootstrap are the safer evidence.

McNemar "a vs b" = windows only the first model gets right vs windows only the second gets right.

| comparison | macro-F1 | McNemar all windows | McNemar hit windows | fold wins | bootstrap 95 % CI of difference | ahead in resamples |
|---|---|---|---|---|---|---|
| M2 Logistic regression vs B1 Z-THRESH v_absmax | 0.502 vs 0.484 | 264 vs 275, p = 0.667 | 97 vs 71, p = 0.0538 | 5/5 | [-0.017, +0.057] | 83 % |
| M2 Logistic regression vs B3 STDEV(Z) v_std | 0.502 vs 0.454 | 270 vs 238, p = 0.169 | 120 vs 58, p = 4.83e-06 | 5/5 | [+0.023, +0.078] | 100 % |
| M2 Logistic regression vs M1 Gaussian Naive Bayes | 0.502 vs 0.485 | 150 vs 221, p = 0.000279 | 106 vs 48, p = 4.37e-06 | 4/5 | [-0.011, +0.049] | 88 % |
| M2 Logistic regression vs M4 SVM (RBF) | 0.502 vs 0.491 | 255 vs 85, p = 4.94e-20 | 33 vs 72, p = 0.000209 | 4/5 | [-0.010, +0.032] | 84 % |
| M2 Logistic regression vs M8 Neural network (MLP) | 0.502 vs 0.500 | 243 vs 122, p = 3.36e-10 | 47 vs 96, p = 5.97e-05 | 3/5 | [-0.023, +0.024] | 57 % |
| M2 Logistic regression vs M6 Random forest | 0.502 vs 0.484 | 187 vs 165, p = 0.263 | 86 vs 69, p = 0.199 | 3/5 | [-0.009, +0.047] | 91 % |

