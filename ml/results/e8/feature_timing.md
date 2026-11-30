# E8 addition: full cost per window (laptop, Python)

| step | median | 95th percentile |
|---|---|---|
| compute the 16 features (incl. FFT) | 0.822 ms | 1.411 ms |
| model from the exported numbers (48 weights) | 0.0432 ms | 0.0745 ms |

930 windows timed. A new window arrives every 500 ms, so even a phone 10× slower than this laptop would use
about 2 % of the time available. Computing the features costs far more than the model itself. Battery use must be
measured on the phone (sensors running for an hour of driving).
