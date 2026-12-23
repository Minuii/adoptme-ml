# Elve model with AMVGG value-move features: 7-day up/flat/down

_Window 2023-10-01 to 2026-12-22, 4,908 pet variants, 427,651 rows. Flat = move under 2%. Class shares down/flat/up: 3.5%, 93.1%, 3.4%._

Walk-forward by month (4 test months), averages:

| model                       |   accuracy |   macro F1 |   up precision |   up recall |   down precision |   down recall |   log loss |   up avg precision |   up precision @30% recall |   down avg precision |   down precision @30% recall |   top-20 mean 7d change |
|:----------------------------|-----------:|-----------:|---------------:|------------:|-----------------:|--------------:|-----------:|-------------------:|---------------------------:|---------------------:|-----------------------------:|------------------------:|
| always flat                 |      0.905 |      0.317 |        nan     |       0.000 |          nan     |         0.000 |      0.660 |              0.033 |                      0.033 |                0.062 |                        0.062 |                 nan     |
| repeat last change (30d)    |      0.757 |      0.494 |          0.190 |       0.616 |            0.236 |         0.606 |      1.679 |              0.129 |                      0.190 |                0.169 |                        0.236 |                   0.009 |
| AMVGG moved first (30d gap) |      0.769 |      0.423 |          0.084 |       0.340 |            0.236 |         0.303 |      1.599 |              0.051 |                      0.072 |                0.119 |                        0.176 |                  -0.010 |
| logistic regression         |      0.908 |      0.488 |          0.429 |       0.157 |            0.590 |         0.216 |      0.299 |              0.256 |                      0.349 |                0.367 |                        0.521 |                   0.035 |
| gradient boosting           |      0.909 |      0.536 |          0.429 |       0.278 |            0.578 |         0.254 |      0.294 |              0.314 |                      0.435 |                0.382 |                        0.515 |                   0.063 |
| logistic regression + amvgg |      0.909 |      0.503 |          0.464 |       0.191 |            0.596 |         0.226 |      0.292 |              0.300 |                      0.417 |                0.381 |                        0.550 |                   0.056 |
| gradient boosting + amvgg   |      0.920 |      0.605 |          0.541 |       0.335 |            0.661 |         0.345 |      0.270 |              0.402 |                      0.607 |                0.492 |                        0.710 |                   0.099 |


## Top-20 picks: how solid is the gain

Mean 7-day change of the picks. *new picks every 7d* counts each bet once (daily picks are held 7 days and overlap); *value >= 0.25* leaves out penny pets, where one step of the list is a huge % move.

| model                       |   top-20 mean 7d change |   top-20 median |   top-20, new picks every 7d |   top-20, value >= 0.25 |   top-20, default only |   top-20, neon only |   top-20, mega only |   universe mean change |
|:----------------------------|------------------------:|----------------:|-----------------------------:|------------------------:|-----------------------:|--------------------:|--------------------:|-----------------------:|
| always flat                 |                 nan     |         nan     |                      nan     |                 nan     |                nan     |             nan     |             nan     |                 -0.005 |
| repeat last change (30d)    |                   0.009 |           0.000 |                        0.014 |                   0.009 |                  0.014 |               0.007 |               0.006 |                 -0.005 |
| AMVGG moved first (30d gap) |                  -0.010 |           0.000 |                       -0.016 |                  -0.009 |                 -0.012 |              -0.007 |              -0.006 |                 -0.005 |
| logistic regression         |                   0.035 |           0.015 |                        0.044 |                   0.035 |                  0.035 |               0.027 |               0.022 |                 -0.005 |
| gradient boosting           |                   0.063 |           0.038 |                        0.057 |                   0.063 |                  0.046 |               0.032 |               0.028 |                 -0.005 |
| logistic regression + amvgg |                   0.056 |           0.035 |                        0.060 |                   0.056 |                  0.042 |               0.037 |               0.032 |                 -0.005 |
| gradient boosting + amvgg   |                   0.099 |           0.073 |                        0.092 |                   0.099 |                  0.068 |               0.051 |               0.047 |                 -0.005 |


### Range over months (90%, months resampled 2,000 times)

| model                       | picks                      |   months |   mean |     5% |    95% |   months beating all pets |
|:----------------------------|:---------------------------|---------:|-------:|-------:|-------:|--------------------------:|
| repeat last change (30d)    | top-20 mean 7d change      |        4 |  0.009 |  0.002 |  0.013 |                     1.000 |
| repeat last change (30d)    | top-20, new picks every 7d |        4 |  0.014 |  0.003 |  0.024 |                     1.000 |
| AMVGG moved first (30d gap) | top-20 mean 7d change      |        4 | -0.010 | -0.013 | -0.007 |                     0.000 |
| AMVGG moved first (30d gap) | top-20, new picks every 7d |        4 | -0.016 | -0.021 | -0.010 |                     0.000 |
| logistic regression         | top-20 mean 7d change      |        4 |  0.035 |  0.011 |  0.059 |                     1.000 |
| logistic regression         | top-20, new picks every 7d |        4 |  0.044 |  0.021 |  0.067 |                     1.000 |
| gradient boosting           | top-20 mean 7d change      |        4 |  0.063 |  0.031 |  0.098 |                     1.000 |
| gradient boosting           | top-20, new picks every 7d |        4 |  0.057 |  0.025 |  0.089 |                     1.000 |
| logistic regression + amvgg | top-20 mean 7d change      |        4 |  0.056 |  0.026 |  0.086 |                     1.000 |
| logistic regression + amvgg | top-20, new picks every 7d |        4 |  0.060 |  0.029 |  0.090 |                     1.000 |
| gradient boosting + amvgg   | top-20 mean 7d change      |        4 |  0.099 |  0.050 |  0.143 |                     1.000 |
| gradient boosting + amvgg   | top-20, new picks every 7d |        4 |  0.092 |  0.047 |  0.143 |                     1.000 |


## Per month: macro F1

| month   |   AMVGG moved first (30d gap) |   always flat |   gradient boosting |   gradient boosting + amvgg |   logistic regression |   logistic regression + amvgg |   repeat last change (30d) |
|:--------|------------------------------:|--------------:|--------------------:|----------------------------:|----------------------:|------------------------------:|---------------------------:|
| 2026-09 |                         0.383 |         0.318 |               0.499 |                       0.558 |                 0.480 |                         0.486 |                      0.446 |
| 2026-10 |                         0.456 |         0.318 |               0.502 |                       0.615 |                 0.501 |                         0.531 |                      0.510 |
| 2026-11 |                         0.445 |         0.315 |               0.552 |                       0.614 |                 0.463 |                         0.478 |                      0.517 |
| 2026-12 |                         0.408 |         0.316 |               0.593 |                       0.631 |                 0.505 |                         0.519 |                      0.505 |


## Logistic regression: features pushing toward up (+) or down (-), last fold

|                           |   up minus down coef |
|:--------------------------|---------------------:|
| last_change missing       |               -0.282 |
| no_potion                 |               -0.281 |
| days_since_change missing |               -0.279 |
| kind_mega                 |               -0.243 |
| pet_dn_3                  |               -0.237 |
| pet_dn_14                 |               -0.191 |
| gg_n_dn_30                |               -0.125 |
| gg_ret_30                 |               -0.111 |
| rarity_uncommon           |                0.207 |
| gg_n_up_30                |                0.208 |
| mkt_up_share_7            |                0.232 |
| days_since_change         |                0.256 |
| kind_default              |                0.341 |
| log_value                 |                0.361 |
| gg_last_change            |                0.378 |
| last_change               |                0.464 |