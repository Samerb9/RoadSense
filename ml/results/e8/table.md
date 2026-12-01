# E8: does it fit on a phone? (proposal constraint)

**Answer:** yes, by a wide margin. Budget: < 1 MB and < 1 ms of model time per window (a window arrives every 0.5 s).

| measure | value |
|---|---|
| model file (`final_model.joblib`, pipeline incl. scaler) | 2.5 KB |
| model time per window, batch of 1,000 (median of 20 runs) | 0.0010 ms |
| one call with one window (median / 95th percentile of 300) | 0.699 / 1.012 ms |
| arithmetic of the model itself | 16 log/scale steps + 48 multiply-adds + softmax over 3 classes |

The single-call time is mostly scikit-learn's per-call overhead; on the phone the model is 3 × 16 weights + 3 biases, which can be written out in a few lines of code. Laptop: x86_64, 2 cores. These are model-only laptop times. The phone's 0.544 ms mean covers feature extraction plus the model (`docs/evidence/latency.md`), and the jest benchmark's 2.5 ms is the same path on a laptop under test. Phone latency and battery are measured on the app side.
