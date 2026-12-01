# Elve model with offer and game-update (news) features: 90-day up/flat/down

_Window 2023-10-01 to 2026-11-30, 4,830 pet variants, 1,540,975 rows. Flat = move under 10%. Class shares down/flat/up: 12.6%, 75.2%, 12.3%._

Walk-forward by month (14 test months), averages:

| model                                 |   accuracy |   macro F1 |   up precision |   up recall |   down precision |   down recall |   log loss |   up avg precision |   up precision @30% recall |   down avg precision |   down precision @30% recall |   top-20 mean 90d change |
|:--------------------------------------|-----------:|-----------:|---------------:|------------:|-----------------:|--------------:|-----------:|-------------------:|---------------------------:|---------------------:|-----------------------------:|-------------------------:|
| always flat                           |      0.626 |      0.252 |        nan     |       0.000 |          nan     |         0.000 |      2.583 |              0.157 |                      0.157 |                0.216 |                        0.216 |                  nan     |
| repeat last change (30d)              |      0.580 |      0.454 |          0.356 |       0.388 |            0.421 |         0.321 |      2.901 |              0.230 |                      0.290 |                0.279 |                        0.309 |                    0.149 |
| logistic regression                   |      0.625 |      0.408 |          0.530 |       0.189 |            0.490 |         0.182 |      0.955 |              0.326 |                      0.383 |                0.357 |                        0.407 |                    0.156 |
| gradient boosting                     |      0.564 |      0.407 |          0.381 |       0.244 |            0.429 |         0.272 |      1.013 |              0.286 |                      0.327 |                0.371 |                        0.415 |                    0.165 |
| logistic regression + offers          |      0.599 |      0.414 |          0.509 |       0.218 |            0.479 |         0.240 |      0.933 |              0.365 |                      0.430 |                0.381 |                        0.441 |                    0.224 |
| gradient boosting + offers            |      0.552 |      0.419 |          0.382 |       0.293 |            0.461 |         0.299 |      1.008 |              0.313 |                      0.362 |                0.401 |                        0.458 |                    0.215 |
| logistic regression + events          |      0.623 |      0.413 |          0.500 |       0.201 |            0.484 |         0.192 |      0.972 |              0.320 |                      0.372 |                0.367 |                        0.399 |                    0.157 |
| gradient boosting + events            |      0.569 |      0.395 |          0.360 |       0.245 |            0.448 |         0.222 |      1.035 |              0.272 |                      0.304 |                0.385 |                        0.425 |                    0.154 |
| logistic regression + offers + events |      0.600 |      0.420 |          0.491 |       0.229 |            0.475 |         0.256 |      0.943 |              0.359 |                      0.420 |                0.387 |                        0.425 |                    0.214 |
| gradient boosting + offers + events   |      0.548 |      0.403 |          0.365 |       0.289 |            0.478 |         0.258 |      1.029 |              0.301 |                      0.339 |                0.403 |                        0.463 |                    0.214 |


## Top-20 picks: how solid is the gain

Mean 90-day change of the picks. *new picks every 90d* counts each bet once (daily picks are held 90 days and overlap); *value >= 0.25* leaves out penny pets, where one step of the list is a huge % move.

| model                                 |   top-20 mean 90d change |   top-20 median |   top-20, new picks every 90d |   top-20, value >= 0.25 |   top-20, default only |   top-20, neon only |   top-20, mega only |   universe mean change |
|:--------------------------------------|-------------------------:|----------------:|------------------------------:|------------------------:|-----------------------:|--------------------:|--------------------:|-----------------------:|
| always flat                           |                  nan     |         nan     |                       nan     |                 nan     |                nan     |             nan     |             nan     |                  0.006 |
| repeat last change (30d)              |                    0.149 |           0.047 |                         0.148 |                   0.152 |                  0.193 |               0.124 |               0.104 |                  0.006 |
| logistic regression                   |                    0.156 |           0.115 |                         0.136 |                   0.158 |                  0.193 |               0.138 |               0.101 |                  0.006 |
| gradient boosting                     |                    0.165 |           0.074 |                         0.167 |                   0.153 |                  0.182 |               0.108 |               0.121 |                  0.006 |
| logistic regression + offers          |                    0.224 |           0.127 |                         0.226 |                   0.226 |                  0.254 |               0.206 |               0.146 |                  0.006 |
| gradient boosting + offers            |                    0.215 |           0.119 |                         0.202 |                   0.253 |                  0.232 |               0.207 |               0.185 |                  0.006 |
| logistic regression + events          |                    0.157 |           0.113 |                         0.142 |                   0.157 |                  0.192 |               0.133 |               0.103 |                  0.006 |
| gradient boosting + events            |                    0.154 |           0.078 |                         0.141 |                   0.163 |                  0.173 |               0.118 |               0.116 |                  0.006 |
| logistic regression + offers + events |                    0.214 |           0.125 |                         0.221 |                   0.215 |                  0.239 |               0.188 |               0.150 |                  0.006 |
| gradient boosting + offers + events   |                    0.214 |           0.119 |                         0.226 |                   0.252 |                  0.228 |               0.196 |               0.174 |                  0.006 |


### Range over months (90%, months resampled 2,000 times)

| model                                 | picks                       |   months |   mean |    5% |   95% |   months beating all pets |
|:--------------------------------------|:----------------------------|---------:|-------:|------:|------:|--------------------------:|
| repeat last change (30d)              | top-20 mean 90d change      |       14 |  0.149 | 0.111 | 0.192 |                     1.000 |
| repeat last change (30d)              | top-20, new picks every 90d |       14 |  0.148 | 0.102 | 0.198 |                     1.000 |
| logistic regression                   | top-20 mean 90d change      |       14 |  0.156 | 0.060 | 0.243 |                     0.786 |
| logistic regression                   | top-20, new picks every 90d |       14 |  0.136 | 0.038 | 0.235 |                     0.714 |
| gradient boosting                     | top-20 mean 90d change      |       14 |  0.165 | 0.119 | 0.218 |                     1.000 |
| gradient boosting                     | top-20, new picks every 90d |       14 |  0.167 | 0.103 | 0.235 |                     0.929 |
| logistic regression + offers          | top-20 mean 90d change      |       14 |  0.224 | 0.105 | 0.330 |                     0.857 |
| logistic regression + offers          | top-20, new picks every 90d |       14 |  0.226 | 0.109 | 0.348 |                     0.929 |
| gradient boosting + offers            | top-20 mean 90d change      |       14 |  0.215 | 0.158 | 0.269 |                     1.000 |
| gradient boosting + offers            | top-20, new picks every 90d |       14 |  0.202 | 0.131 | 0.274 |                     1.000 |
| logistic regression + events          | top-20 mean 90d change      |       14 |  0.157 | 0.068 | 0.246 |                     0.786 |
| logistic regression + events          | top-20, new picks every 90d |       14 |  0.142 | 0.050 | 0.234 |                     0.786 |
| gradient boosting + events            | top-20 mean 90d change      |       14 |  0.154 | 0.105 | 0.205 |                     1.000 |
| gradient boosting + events            | top-20, new picks every 90d |       14 |  0.141 | 0.088 | 0.200 |                     0.857 |
| logistic regression + offers + events | top-20 mean 90d change      |       14 |  0.214 | 0.101 | 0.323 |                     0.857 |
| logistic regression + offers + events | top-20, new picks every 90d |       14 |  0.221 | 0.102 | 0.337 |                     0.929 |
| gradient boosting + offers + events   | top-20 mean 90d change      |       14 |  0.214 | 0.151 | 0.280 |                     1.000 |
| gradient boosting + offers + events   | top-20, new picks every 90d |       14 |  0.226 | 0.154 | 0.302 |                     0.929 |


## Per month: macro F1

| month   |   always flat |   gradient boosting |   gradient boosting + events |   gradient boosting + offers |   gradient boosting + offers + events |   logistic regression |   logistic regression + events |   logistic regression + offers |   logistic regression + offers + events |   repeat last change (30d) |
|:--------|--------------:|--------------------:|-----------------------------:|-----------------------------:|--------------------------------------:|----------------------:|-------------------------------:|-------------------------------:|----------------------------------------:|---------------------------:|
| 2025-08 |         0.286 |               0.467 |                        0.457 |                        0.466 |                                 0.460 |                 0.410 |                          0.434 |                          0.396 |                                   0.421 |                      0.500 |
| 2025-09 |         0.281 |               0.438 |                        0.420 |                        0.426 |                                 0.412 |                 0.398 |                          0.405 |                          0.406 |                                   0.422 |                      0.505 |
| 2025-10 |         0.270 |               0.434 |                        0.419 |                        0.437 |                                 0.420 |                 0.401 |                          0.401 |                          0.397 |                                   0.408 |                      0.473 |
| 2025-11 |         0.274 |               0.442 |                        0.413 |                        0.447 |                                 0.420 |                 0.432 |                          0.424 |                          0.437 |                                   0.428 |                      0.501 |
| 2025-12 |         0.272 |               0.441 |                        0.400 |                        0.463 |                                 0.429 |                 0.472 |                          0.460 |                          0.473 |                                   0.464 |                      0.494 |
| 2026-01 |         0.263 |               0.475 |                        0.429 |                        0.511 |                                 0.473 |                 0.453 |                          0.446 |                          0.468 |                                   0.459 |                      0.499 |
| 2026-02 |         0.174 |               0.351 |                        0.327 |                        0.389 |                                 0.360 |                 0.277 |                          0.286 |                          0.330 |                                   0.334 |                      0.382 |
| 2026-03 |         0.161 |               0.324 |                        0.326 |                        0.370 |                                 0.355 |                 0.289 |                          0.296 |                          0.350 |                                   0.346 |                      0.391 |
| 2026-04 |         0.154 |               0.327 |                        0.305 |                        0.367 |                                 0.349 |                 0.309 |                          0.307 |                          0.370 |                                   0.362 |                      0.428 |
| 2026-05 |         0.259 |               0.473 |                        0.451 |                        0.496 |                                 0.480 |                 0.410 |                          0.406 |                          0.417 |                                   0.414 |                      0.317 |
| 2026-06 |         0.272 |               0.431 |                        0.414 |                        0.474 |                                 0.455 |                 0.478 |                          0.477 |                          0.486 |                                   0.489 |                      0.476 |
| 2026-07 |         0.283 |               0.386 |                        0.420 |                        0.360 |                                 0.375 |                 0.465 |                          0.480 |                          0.403 |                                   0.426 |                      0.479 |
| 2026-08 |         0.288 |               0.393 |                        0.382 |                        0.333 |                                 0.333 |                 0.434 |                          0.440 |                          0.389 |                                   0.412 |                      0.456 |
| 2026-09 |         0.291 |               0.317 |                        0.372 |                        0.318 |                                 0.327 |                 0.489 |                          0.514 |                          0.475 |                                   0.492 |                      0.455 |


## Logistic regression: features pushing toward up (+) or down (-), last fold

|                           |   up minus down coef |
|:--------------------------|---------------------:|
| days_since_change missing |               -1.194 |
| no_potion                 |               -0.518 |
| elve_demand_chg           |               -0.377 |
| kind_mega                 |               -0.311 |
| rarity_legendary          |               -0.243 |
| kind_neon                 |               -0.231 |
| elve_want_7               |               -0.219 |
| rarity_ultra rare         |               -0.205 |
| rarity_common             |                0.181 |
| days_since_change         |                0.189 |
| rarity_uncommon           |                0.282 |
| ev_age                    |                0.353 |
| elve_kind_demand_14       |                0.387 |
| kind_default              |                0.541 |
| elve_offer_7              |                0.632 |
| elve_demand_7             |                1.017 |