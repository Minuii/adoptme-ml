# Elve model with offer and game-update (news) features: 30-day up/flat/down

_Window 2023-10-01 to 2026-11-30, 4,830 pet variants, 1,540,975 rows. Flat = move under 5%. Class shares down/flat/up: 7.9%, 84.5%, 7.6%._

Walk-forward by month (17 test months), averages:

| model                                 |   accuracy |   macro F1 |   up precision |   up recall |   down precision |   down recall |   log loss |   up avg precision |   up precision @30% recall |   down avg precision |   down precision @30% recall |   top-20 mean 30d change |
|:--------------------------------------|-----------:|-----------:|---------------:|------------:|-----------------:|--------------:|-----------:|-------------------:|---------------------------:|---------------------:|-----------------------------:|-------------------------:|
| always flat                           |      0.768 |      0.287 |          0.000 |       0.000 |            0.000 |         0.000 |      1.603 |              0.105 |                      0.105 |                0.126 |                        0.126 |                  nan     |
| repeat last change (30d)              |      0.676 |      0.495 |          0.296 |       0.468 |            0.342 |         0.436 |      2.241 |              0.195 |                      0.296 |                0.219 |                        0.342 |                    0.064 |
| logistic regression                   |      0.770 |      0.444 |          0.488 |       0.172 |            0.493 |         0.178 |      0.671 |              0.303 |                      0.406 |                0.328 |                        0.426 |                    0.105 |
| gradient boosting                     |      0.765 |      0.446 |          0.456 |       0.169 |            0.488 |         0.199 |      0.665 |              0.291 |                      0.364 |                0.358 |                        0.433 |                    0.104 |
| logistic regression + offers          |      0.771 |      0.455 |          0.493 |       0.183 |            0.509 |         0.202 |      0.654 |              0.327 |                      0.434 |                0.350 |                        0.454 |                    0.130 |
| gradient boosting + offers            |      0.765 |      0.460 |          0.460 |       0.195 |            0.504 |         0.223 |      0.662 |              0.312 |                      0.394 |                0.378 |                        0.465 |                    0.141 |
| logistic regression + events          |      0.771 |      0.451 |          0.494 |       0.171 |            0.495 |         0.197 |      0.667 |              0.304 |                      0.408 |                0.341 |                        0.448 |                    0.108 |
| gradient boosting + events            |      0.767 |      0.450 |          0.451 |       0.168 |            0.530 |         0.207 |      0.670 |              0.290 |                      0.365 |                0.379 |                        0.453 |                    0.107 |
| logistic regression + offers + events |      0.772 |      0.461 |          0.503 |       0.182 |            0.510 |         0.217 |      0.649 |              0.328 |                      0.436 |                0.363 |                        0.479 |                    0.133 |
| gradient boosting + offers + events   |      0.766 |      0.460 |          0.458 |       0.191 |            0.528 |         0.219 |      0.663 |              0.310 |                      0.390 |                0.391 |                        0.470 |                    0.138 |


## Top-20 picks: how solid is the gain

Mean 30-day change of the picks. *new picks every 30d* counts each bet once (daily picks are held 30 days and overlap); *value >= 0.25* leaves out penny pets, where one step of the list is a huge % move.

| model                                 |   top-20 mean 30d change |   top-20 median |   top-20, new picks every 30d |   top-20, value >= 0.25 |   top-20, default only |   top-20, neon only |   top-20, mega only |   universe mean change |
|:--------------------------------------|-------------------------:|----------------:|------------------------------:|------------------------:|-----------------------:|--------------------:|--------------------:|-----------------------:|
| always flat                           |                  nan     |         nan     |                       nan     |                 nan     |                nan     |             nan     |             nan     |                  0.002 |
| repeat last change (30d)              |                    0.064 |           0.012 |                         0.056 |                   0.061 |                  0.082 |               0.053 |               0.049 |                  0.002 |
| logistic regression                   |                    0.105 |           0.065 |                         0.113 |                   0.103 |                  0.119 |               0.097 |               0.079 |                  0.002 |
| gradient boosting                     |                    0.104 |           0.050 |                         0.107 |                   0.105 |                  0.124 |               0.097 |               0.082 |                  0.002 |
| logistic regression + offers          |                    0.130 |           0.081 |                         0.136 |                   0.128 |                  0.131 |               0.109 |               0.091 |                  0.002 |
| gradient boosting + offers            |                    0.141 |           0.082 |                         0.147 |                   0.138 |                  0.152 |               0.109 |               0.098 |                  0.002 |
| logistic regression + events          |                    0.108 |           0.065 |                         0.122 |                   0.104 |                  0.121 |               0.096 |               0.081 |                  0.002 |
| gradient boosting + events            |                    0.107 |           0.052 |                         0.111 |                   0.106 |                  0.126 |               0.098 |               0.082 |                  0.002 |
| logistic regression + offers + events |                    0.133 |           0.083 |                         0.147 |                   0.131 |                  0.133 |               0.112 |               0.096 |                  0.002 |
| gradient boosting + offers + events   |                    0.138 |           0.084 |                         0.150 |                   0.139 |                  0.148 |               0.115 |               0.103 |                  0.002 |


### Range over months (90%, months resampled 2,000 times)

| model                                 | picks                       |   months |   mean |    5% |   95% |   months beating all pets |
|:--------------------------------------|:----------------------------|---------:|-------:|------:|------:|--------------------------:|
| repeat last change (30d)              | top-20 mean 30d change      |       17 |  0.064 | 0.049 | 0.079 |                     1.000 |
| repeat last change (30d)              | top-20, new picks every 30d |       17 |  0.056 | 0.036 | 0.075 |                     0.882 |
| logistic regression                   | top-20 mean 30d change      |       17 |  0.105 | 0.081 | 0.131 |                     0.941 |
| logistic regression                   | top-20, new picks every 30d |       17 |  0.113 | 0.067 | 0.165 |                     0.941 |
| gradient boosting                     | top-20 mean 30d change      |       17 |  0.104 | 0.073 | 0.138 |                     0.941 |
| gradient boosting                     | top-20, new picks every 30d |       17 |  0.107 | 0.068 | 0.140 |                     0.941 |
| logistic regression + offers          | top-20 mean 30d change      |       17 |  0.130 | 0.101 | 0.158 |                     1.000 |
| logistic regression + offers          | top-20, new picks every 30d |       17 |  0.136 | 0.088 | 0.193 |                     1.000 |
| gradient boosting + offers            | top-20 mean 30d change      |       17 |  0.141 | 0.111 | 0.175 |                     1.000 |
| gradient boosting + offers            | top-20, new picks every 30d |       17 |  0.147 | 0.109 | 0.184 |                     1.000 |
| logistic regression + events          | top-20 mean 30d change      |       17 |  0.108 | 0.084 | 0.133 |                     1.000 |
| logistic regression + events          | top-20, new picks every 30d |       17 |  0.122 | 0.073 | 0.175 |                     0.941 |
| gradient boosting + events            | top-20 mean 30d change      |       17 |  0.107 | 0.076 | 0.136 |                     1.000 |
| gradient boosting + events            | top-20, new picks every 30d |       17 |  0.111 | 0.081 | 0.142 |                     0.941 |
| logistic regression + offers + events | top-20 mean 30d change      |       17 |  0.133 | 0.106 | 0.160 |                     1.000 |
| logistic regression + offers + events | top-20, new picks every 30d |       17 |  0.147 | 0.097 | 0.204 |                     1.000 |
| gradient boosting + offers + events   | top-20 mean 30d change      |       17 |  0.138 | 0.105 | 0.172 |                     1.000 |
| gradient boosting + offers + events   | top-20, new picks every 30d |       17 |  0.150 | 0.108 | 0.194 |                     1.000 |


## Per month: macro F1

| month   |   always flat |   gradient boosting |   gradient boosting + events |   gradient boosting + offers |   gradient boosting + offers + events |   logistic regression |   logistic regression + events |   logistic regression + offers |   logistic regression + offers + events |   repeat last change (30d) |
|:--------|--------------:|--------------------:|-----------------------------:|-----------------------------:|--------------------------------------:|----------------------:|-------------------------------:|-------------------------------:|----------------------------------------:|---------------------------:|
| 2025-06 |         0.303 |               0.445 |                        0.466 |                        0.461 |                                 0.465 |                 0.350 |                          0.383 |                          0.367 |                                   0.393 |                      0.495 |
| 2025-07 |         0.298 |               0.481 |                        0.475 |                        0.464 |                                 0.475 |                 0.369 |                          0.394 |                          0.370 |                                   0.396 |                      0.511 |
| 2025-08 |         0.310 |               0.449 |                        0.455 |                        0.436 |                                 0.442 |                 0.416 |                          0.430 |                          0.397 |                                   0.415 |                      0.497 |
| 2025-09 |         0.311 |               0.428 |                        0.440 |                        0.419 |                                 0.424 |                 0.466 |                          0.465 |                          0.462 |                                   0.460 |                      0.540 |
| 2025-10 |         0.297 |               0.417 |                        0.423 |                        0.425 |                                 0.426 |                 0.434 |                          0.441 |                          0.431 |                                   0.436 |                      0.524 |
| 2025-11 |         0.299 |               0.438 |                        0.448 |                        0.446 |                                 0.453 |                 0.453 |                          0.451 |                          0.451 |                                   0.448 |                      0.501 |
| 2025-12 |         0.284 |               0.402 |                        0.386 |                        0.412 |                                 0.405 |                 0.442 |                          0.438 |                          0.444 |                                   0.442 |                      0.514 |
| 2026-01 |         0.305 |               0.437 |                        0.443 |                        0.466 |                                 0.472 |                 0.507 |                          0.501 |                          0.534 |                                   0.530 |                      0.497 |
| 2026-02 |         0.294 |               0.452 |                        0.438 |                        0.489 |                                 0.476 |                 0.434 |                          0.427 |                          0.459 |                                   0.447 |                      0.506 |
| 2026-03 |         0.262 |               0.376 |                        0.384 |                        0.387 |                                 0.395 |                 0.388 |                          0.398 |                          0.406 |                                   0.418 |                      0.515 |
| 2026-04 |         0.157 |               0.236 |                        0.228 |                        0.260 |                                 0.246 |                 0.257 |                          0.250 |                          0.280 |                                   0.266 |                      0.414 |
| 2026-05 |         0.274 |               0.509 |                        0.475 |                        0.519 |                                 0.500 |                 0.474 |                          0.472 |                          0.500 |                                   0.499 |                      0.338 |
| 2026-06 |         0.287 |               0.479 |                        0.487 |                        0.514 |                                 0.506 |                 0.557 |                          0.556 |                          0.557 |                                   0.558 |                      0.526 |
| 2026-07 |         0.296 |               0.484 |                        0.507 |                        0.505 |                                 0.505 |                 0.511 |                          0.532 |                          0.529 |                                   0.538 |                      0.535 |
| 2026-08 |         0.296 |               0.508 |                        0.536 |                        0.539 |                                 0.542 |                 0.479 |                          0.495 |                          0.503 |                                   0.520 |                      0.495 |
| 2026-09 |         0.305 |               0.496 |                        0.516 |                        0.510 |                                 0.515 |                 0.479 |                          0.500 |                          0.503 |                                   0.524 |                      0.489 |
| 2026-10 |         0.304 |               0.542 |                        0.545 |                        0.571 |                                 0.573 |                 0.537 |                          0.540 |                          0.548 |                                   0.552 |                      0.515 |


## Logistic regression: features pushing toward up (+) or down (-), last fold

|                     |   up minus down coef |
|:--------------------|---------------------:|
| no_potion           |               -0.593 |
| elve_demand_chg     |               -0.365 |
| kind_mega           |               -0.266 |
| pet_dn_14           |               -0.235 |
| kind_neon           |               -0.195 |
| rarity_legendary    |               -0.178 |
| n_dn_30             |               -0.155 |
| rarity_ultra rare   |               -0.128 |
| rarity_uncommon     |                0.204 |
| elve_offer_7        |                0.223 |
| mkt_up_share_7      |                0.230 |
| last_change         |                0.315 |
| days_since_change   |                0.342 |
| elve_kind_demand_14 |                0.353 |
| kind_default        |                0.461 |
| elve_demand_7       |                0.750 |