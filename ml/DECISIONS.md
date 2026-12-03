# Decisions (method choices, with date and reason)
| Date | Decision | Reason |
|---|---|---|
| 2026-11-30 | final model = logistic regression (selection-rule reading below accepted) | best score, already a simple model |
| 2026-11-30 | remove the second dataset and E9; "different car and phone" is reported as not tested | only 6 pothole windows, too small to support a claim |
| 2026-11-29 | Remove the 106 exact duplicate rows in code | duplicated recordings double-count windows |
| 2026-11-29 | Main baseline = B1 Z-THRESH (`v_absmax`) | the proposal's rule; fixed before results |
| 2026-11-29 | Selection rule 2 ("a simple model within 0.02 wins") applies only when the best model is not already simple (NB, logistic regression, tree) | the best model, logistic regression, is itself one of the simple models; stepping down to Naive Bayes would lose 0.017 for no gain in simplicity. Confirmed 2026-11-30. |
| 2026-11-30 | Final model = E1 logistic regression, refit on all 4,751 windows with C = 0.01, L2 (inner search over all 5 folds) | selection rule; E2/E3 variants (best 0.519) are not adopted: picking among many variants on the same folds would be choosing on test results |
| 2026-11-30 | E3 polynomial variant: L2 only with the L-BFGS solver | SAGA did not finish in 30 min on 152 inputs |
| 2026-11-29 | Rule 3 uses McNemar on all windows | as fixed before results; hit-window McNemar, pothole Z-test and block bootstrap reported alongside |
| 2026-12-01 | Update to the 11-30 entry on a different car and phone: it is now tried on two labelled drives with another phone and car (`docs/evidence/third_drive.md`) | small sample; shows behaviour under the shift, not a measured effect of the shift itself |
