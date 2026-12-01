# Elve model with offer and game-update (news) features: 7-day up/flat/down

_Window 2023-10-01 to 2026-11-30, 4,830 pet variants, 1,540,975 rows. Flat = move under 2%. Class shares down/flat/up: 3.5%, 93.1%, 3.5%._

Walk-forward by month (19 test months), averages:

| model                                 |   accuracy |   macro F1 |   up precision |   up recall |   down precision |   down recall |   log loss |   up avg precision |   up precision @30% recall |   down avg precision |   down precision @30% recall |   top-20 mean 7d change |
|:--------------------------------------|-----------:|-----------:|---------------:|------------:|-----------------:|--------------:|-----------:|-------------------:|---------------------------:|---------------------:|-----------------------------:|------------------------:|
| always flat                           |      0.896 |      0.315 |          0.000 |       0.000 |            0.000 |         0.000 |      0.719 |              0.049 |                      0.049 |                0.055 |                        0.055 |                 nan     |
| repeat last change (30d)              |      0.715 |      0.457 |          0.190 |       0.589 |            0.188 |         0.536 |      1.972 |              0.133 |                      0.190 |                0.128 |                        0.188 |                   0.018 |
| logistic regression                   |      0.896 |      0.450 |          0.445 |       0.157 |            0.446 |         0.131 |      0.356 |              0.268 |                      0.365 |                0.238 |                        0.304 |                   0.041 |
| gradient boosting                     |      0.899 |      0.436 |          0.489 |       0.136 |            0.535 |         0.105 |      0.335 |              0.287 |                      0.397 |                0.276 |                        0.336 |                   0.054 |
| logistic regression + offers          |      0.897 |      0.452 |          0.476 |       0.160 |            0.456 |         0.126 |      0.345 |              0.287 |                      0.385 |                0.249 |                        0.315 |                   0.046 |
| gradient boosting + offers            |      0.901 |      0.443 |          0.516 |       0.152 |            0.548 |         0.106 |      0.332 |              0.309 |                      0.427 |                0.292 |                        0.360 |                   0.059 |
| logistic regression + events          |      0.895 |      0.454 |          0.450 |       0.154 |            0.443 |         0.144 |      0.353 |              0.268 |                      0.360 |                0.255 |                        0.331 |                   0.041 |
| gradient boosting + events            |      0.900 |      0.445 |          0.488 |       0.130 |            0.548 |         0.132 |      0.337 |              0.281 |                      0.388 |                0.302 |                        0.376 |                   0.055 |
| logistic regression + offers + events |      0.897 |      0.456 |          0.486 |       0.156 |            0.475 |         0.140 |      0.342 |              0.287 |                      0.382 |                0.266 |                        0.338 |                   0.047 |
| gradient boosting + offers + events   |      0.901 |      0.454 |          0.520 |       0.151 |            0.572 |         0.126 |      0.333 |              0.307 |                      0.419 |                0.310 |                        0.383 |                   0.060 |


## Top-20 picks: how solid is the gain

Mean 7-day change of the picks. *new picks every 7d* counts each bet once (daily picks are held 7 days and overlap); *value >= 0.25* leaves out penny pets, where one step of the list is a huge % move.

| model                                 |   top-20 mean 7d change |   top-20 median |   top-20, new picks every 7d |   top-20, value >= 0.25 |   top-20, default only |   top-20, neon only |   top-20, mega only |   universe mean change |
|:--------------------------------------|------------------------:|----------------:|-----------------------------:|------------------------:|-----------------------:|--------------------:|--------------------:|-----------------------:|
| always flat                           |                 nan     |         nan     |                      nan     |                 nan     |                nan     |             nan     |             nan     |                 -0.000 |
| repeat last change (30d)              |                   0.018 |           0.000 |                        0.016 |                   0.018 |                  0.023 |               0.016 |               0.015 |                 -0.000 |
| logistic regression                   |                   0.041 |           0.023 |                        0.036 |                   0.041 |                  0.037 |               0.032 |               0.028 |                 -0.000 |
| gradient boosting                     |                   0.054 |           0.030 |                        0.056 |                   0.054 |                  0.052 |               0.042 |               0.038 |                 -0.000 |
| logistic regression + offers          |                   0.046 |           0.027 |                        0.042 |                   0.046 |                  0.040 |               0.036 |               0.033 |                 -0.000 |
| gradient boosting + offers            |                   0.059 |           0.032 |                        0.061 |                   0.059 |                  0.055 |               0.045 |               0.042 |                 -0.000 |
| logistic regression + events          |                   0.041 |           0.023 |                        0.037 |                   0.041 |                  0.037 |               0.033 |               0.029 |                 -0.000 |
| gradient boosting + events            |                   0.055 |           0.029 |                        0.055 |                   0.055 |                  0.049 |               0.041 |               0.037 |                 -0.000 |
| logistic regression + offers + events |                   0.047 |           0.028 |                        0.044 |                   0.047 |                  0.042 |               0.035 |               0.033 |                 -0.000 |
| gradient boosting + offers + events   |                   0.060 |           0.033 |                        0.062 |                   0.061 |                  0.053 |               0.045 |               0.042 |                 -0.000 |


### Range over months (90%, months resampled 2,000 times)

| model                                 | picks                      |   months |   mean |    5% |   95% |   months beating all pets |
|:--------------------------------------|:---------------------------|---------:|-------:|------:|------:|--------------------------:|
| repeat last change (30d)              | top-20 mean 7d change      |       19 |  0.018 | 0.014 | 0.022 |                     1.000 |
| repeat last change (30d)              | top-20, new picks every 7d |       19 |  0.016 | 0.011 | 0.021 |                     0.947 |
| logistic regression                   | top-20 mean 7d change      |       19 |  0.041 | 0.033 | 0.049 |                     1.000 |
| logistic regression                   | top-20, new picks every 7d |       19 |  0.036 | 0.029 | 0.044 |                     1.000 |
| gradient boosting                     | top-20 mean 7d change      |       19 |  0.054 | 0.042 | 0.066 |                     0.947 |
| gradient boosting                     | top-20, new picks every 7d |       19 |  0.056 | 0.042 | 0.070 |                     0.947 |
| logistic regression + offers          | top-20 mean 7d change      |       19 |  0.046 | 0.038 | 0.055 |                     1.000 |
| logistic regression + offers          | top-20, new picks every 7d |       19 |  0.042 | 0.035 | 0.050 |                     1.000 |
| gradient boosting + offers            | top-20 mean 7d change      |       19 |  0.059 | 0.048 | 0.071 |                     1.000 |
| gradient boosting + offers            | top-20, new picks every 7d |       19 |  0.061 | 0.047 | 0.075 |                     0.947 |
| logistic regression + events          | top-20 mean 7d change      |       19 |  0.041 | 0.034 | 0.050 |                     1.000 |
| logistic regression + events          | top-20, new picks every 7d |       19 |  0.037 | 0.030 | 0.044 |                     1.000 |
| gradient boosting + events            | top-20 mean 7d change      |       19 |  0.055 | 0.042 | 0.067 |                     1.000 |
| gradient boosting + events            | top-20, new picks every 7d |       19 |  0.055 | 0.044 | 0.067 |                     0.947 |
| logistic regression + offers + events | top-20 mean 7d change      |       19 |  0.047 | 0.039 | 0.055 |                     1.000 |
| logistic regression + offers + events | top-20, new picks every 7d |       19 |  0.044 | 0.036 | 0.051 |                     1.000 |
| gradient boosting + offers + events   | top-20 mean 7d change      |       19 |  0.060 | 0.048 | 0.074 |                     1.000 |
| gradient boosting + offers + events   | top-20, new picks every 7d |       19 |  0.062 | 0.047 | 0.077 |                     0.947 |


## Per month: macro F1

| month   |   always flat |   gradient boosting |   gradient boosting + events |   gradient boosting + offers |   gradient boosting + offers + events |   logistic regression |   logistic regression + events |   logistic regression + offers |   logistic regression + offers + events |   repeat last change (30d) |
|:--------|--------------:|--------------------:|-----------------------------:|-----------------------------:|--------------------------------------:|----------------------:|-------------------------------:|-------------------------------:|----------------------------------------:|---------------------------:|
| 2025-05 |         0.323 |               0.401 |                        0.417 |                        0.391 |                                 0.410 |                 0.353 |                          0.371 |                          0.365 |                                   0.390 |                      0.465 |
| 2025-06 |         0.323 |               0.378 |                        0.408 |                        0.370 |                                 0.403 |                 0.341 |                          0.353 |                          0.342 |                                   0.386 |                      0.414 |
| 2025-07 |         0.320 |               0.353 |                        0.384 |                        0.348 |                                 0.366 |                 0.367 |                          0.400 |                          0.373 |                                   0.397 |                      0.444 |
| 2025-08 |         0.324 |               0.382 |                        0.373 |                        0.373 |                                 0.373 |                 0.398 |                          0.409 |                          0.383 |                                   0.396 |                      0.416 |
| 2025-09 |         0.324 |               0.381 |                        0.371 |                        0.372 |                                 0.397 |                 0.462 |                          0.437 |                          0.457 |                                   0.440 |                      0.490 |
| 2025-10 |         0.319 |               0.407 |                        0.424 |                        0.409 |                                 0.435 |                 0.467 |                          0.464 |                          0.457 |                                   0.450 |                      0.533 |
| 2025-11 |         0.319 |               0.375 |                        0.372 |                        0.371 |                                 0.391 |                 0.446 |                          0.440 |                          0.449 |                                   0.443 |                      0.470 |
| 2025-12 |         0.316 |               0.351 |                        0.383 |                        0.368 |                                 0.404 |                 0.460 |                          0.463 |                          0.464 |                                   0.460 |                      0.464 |
| 2026-01 |         0.316 |               0.473 |                        0.474 |                        0.496 |                                 0.490 |                 0.468 |                          0.459 |                          0.476 |                                   0.473 |                      0.446 |
| 2026-02 |         0.323 |               0.450 |                        0.457 |                        0.499 |                                 0.500 |                 0.479 |                          0.471 |                          0.479 |                                   0.475 |                      0.457 |
| 2026-03 |         0.307 |               0.389 |                        0.407 |                        0.417 |                                 0.426 |                 0.412 |                          0.419 |                          0.415 |                                   0.426 |                      0.511 |
| 2026-04 |         0.287 |               0.407 |                        0.406 |                        0.420 |                                 0.413 |                 0.416 |                          0.414 |                          0.418 |                                   0.413 |                      0.443 |
| 2026-05 |         0.299 |               0.419 |                        0.408 |                        0.426 |                                 0.418 |                 0.444 |                          0.440 |                          0.449 |                                   0.445 |                      0.266 |
| 2026-06 |         0.309 |               0.483 |                        0.468 |                        0.494 |                                 0.492 |                 0.480 |                          0.485 |                          0.478 |                                   0.483 |                      0.454 |
| 2026-07 |         0.312 |               0.496 |                        0.525 |                        0.507 |                                 0.529 |                 0.500 |                          0.504 |                          0.495 |                                   0.496 |                      0.476 |
| 2026-08 |         0.313 |               0.486 |                        0.512 |                        0.500 |                                 0.529 |                 0.474 |                          0.477 |                          0.480 |                                   0.484 |                      0.462 |
| 2026-09 |         0.317 |               0.527 |                        0.532 |                        0.531 |                                 0.537 |                 0.488 |                          0.501 |                          0.498 |                                   0.508 |                      0.445 |
| 2026-10 |         0.317 |               0.599 |                        0.609 |                        0.565 |                                 0.560 |                 0.578 |                          0.584 |                          0.574 |                                   0.573 |                      0.509 |
| 2026-11 |         0.315 |               0.529 |                        0.534 |                        0.556 |                                 0.549 |                 0.525 |                          0.530 |                          0.533 |                                   0.534 |                      0.507 |


## Logistic regression: features pushing toward up (+) or down (-), last fold

|                     |   up minus down coef |
|:--------------------|---------------------:|
| no_potion           |               -0.462 |
| elve_demand_chg     |               -0.333 |
| pet_dn_14           |               -0.246 |
| kind_mega           |               -0.229 |
| rarity_up_share_7   |               -0.215 |
| rarity_legendary    |               -0.189 |
| ev_mention_30       |               -0.131 |
| kind_neon           |               -0.122 |
| n_up_30             |                0.194 |
| pet_up_3            |                0.203 |
| rarity_up_share_30  |                0.211 |
| days_since_change   |                0.230 |
| elve_kind_demand_14 |                0.309 |
| last_change         |                0.333 |
| kind_default        |                0.350 |
| elve_demand_7       |                0.795 |