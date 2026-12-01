# Elve model with offer and game-update (news) features: 90-day up/flat/down

_Window 2023-10-01 to 2026-11-30, 4,830 pet variants, 1,540,975 rows. Flat = move under 10%. Class shares down/flat/up: 12.6%, 75.2%, 12.3%._

Walk-forward by month (14 test months), averages:

| model                                 |   accuracy |   macro F1 |   up precision |   up recall |   down precision |   down recall |   log loss |   up avg precision |   up precision @30% recall |   down avg precision |   down precision @30% recall |   top-20 mean 90d change |
|:--------------------------------------|-----------:|-----------:|---------------:|------------:|-----------------:|--------------:|-----------:|-------------------:|---------------------------:|---------------------:|-----------------------------:|-------------------------:|
| always flat                           |      0.626 |      0.252 |          0.000 |       0.000 |            0.000 |         0.000 |      2.583 |              0.157 |                      0.157 |                0.216 |                        0.216 |                  nan     |
| repeat last change (30d)              |      0.580 |      0.454 |          0.356 |       0.388 |            0.421 |         0.321 |      2.901 |              0.230 |                      0.290 |                0.279 |                        0.309 |                    0.149 |
| logistic regression                   |      0.633 |      0.413 |          0.576 |       0.187 |            0.488 |         0.185 |      0.963 |              0.330 |                      0.405 |                0.358 |                        0.401 |                    0.195 |
| gradient boosting                     |      0.564 |      0.407 |          0.381 |       0.244 |            0.429 |         0.272 |      1.013 |              0.286 |                      0.327 |                0.371 |                        0.415 |                    0.165 |
| logistic regression + offers          |      0.616 |      0.420 |          0.551 |       0.208 |            0.500 |         0.227 |      0.940 |              0.371 |                      0.462 |                0.387 |                        0.452 |                    0.249 |
| gradient boosting + offers            |      0.552 |      0.419 |          0.382 |       0.293 |            0.461 |         0.299 |      1.008 |              0.313 |                      0.362 |                0.401 |                        0.458 |                    0.215 |
| logistic regression + events          |      0.630 |      0.417 |          0.558 |       0.193 |            0.483 |         0.198 |      0.962 |              0.333 |                      0.405 |                0.363 |                        0.409 |                    0.196 |
| gradient boosting + events            |      0.569 |      0.395 |          0.360 |       0.245 |            0.448 |         0.222 |      1.035 |              0.272 |                      0.304 |                0.385 |                        0.425 |                    0.154 |
| logistic regression + offers + events |      0.613 |      0.425 |          0.535 |       0.222 |            0.494 |         0.243 |      0.940 |              0.371 |                      0.455 |                0.391 |                        0.458 |                    0.249 |
| gradient boosting + offers + events   |      0.548 |      0.403 |          0.365 |       0.289 |            0.478 |         0.258 |      1.029 |              0.301 |                      0.339 |                0.403 |                        0.463 |                    0.214 |


## Top-20 picks: how solid is the gain

Mean 90-day change of the picks. *new picks every 90d* counts each bet once (daily picks are held 90 days and overlap); *value >= 0.25* leaves out penny pets, where one step of the list is a huge % move.

| model                                 |   top-20 mean 90d change |   top-20 median |   top-20, new picks every 90d |   top-20, value >= 0.25 |   top-20, default only |   top-20, neon only |   top-20, mega only |   universe mean change |
|:--------------------------------------|-------------------------:|----------------:|------------------------------:|------------------------:|-----------------------:|--------------------:|--------------------:|-----------------------:|
| always flat                           |                  nan     |         nan     |                       nan     |                 nan     |                nan     |             nan     |             nan     |                  0.006 |
| repeat last change (30d)              |                    0.149 |           0.047 |                         0.148 |                   0.152 |                  0.193 |               0.124 |               0.104 |                  0.006 |
| logistic regression                   |                    0.195 |           0.135 |                         0.189 |                   0.197 |                  0.240 |               0.163 |               0.132 |                  0.006 |
| gradient boosting                     |                    0.165 |           0.074 |                         0.167 |                   0.153 |                  0.182 |               0.108 |               0.121 |                  0.006 |
| logistic regression + offers          |                    0.249 |           0.155 |                         0.240 |                   0.249 |                  0.275 |               0.211 |               0.171 |                  0.006 |
| gradient boosting + offers            |                    0.215 |           0.119 |                         0.202 |                   0.253 |                  0.232 |               0.207 |               0.185 |                  0.006 |
| logistic regression + events          |                    0.196 |           0.127 |                         0.202 |                   0.197 |                  0.240 |               0.156 |               0.123 |                  0.006 |
| gradient boosting + events            |                    0.154 |           0.078 |                         0.141 |                   0.163 |                  0.173 |               0.118 |               0.116 |                  0.006 |
| logistic regression + offers + events |                    0.249 |           0.154 |                         0.239 |                   0.248 |                  0.271 |               0.211 |               0.170 |                  0.006 |
| gradient boosting + offers + events   |                    0.214 |           0.119 |                         0.226 |                   0.252 |                  0.228 |               0.196 |               0.174 |                  0.006 |


### Range over months (90%, months resampled 2,000 times)

| model                                 | picks                       |   months |   mean |    5% |   95% |   months beating all pets |
|:--------------------------------------|:----------------------------|---------:|-------:|------:|------:|--------------------------:|
| repeat last change (30d)              | top-20 mean 90d change      |       14 |  0.149 | 0.111 | 0.192 |                     1.000 |
| repeat last change (30d)              | top-20, new picks every 90d |       14 |  0.148 | 0.102 | 0.198 |                     1.000 |
| logistic regression                   | top-20 mean 90d change      |       14 |  0.195 | 0.077 | 0.313 |                     0.714 |
| logistic regression                   | top-20, new picks every 90d |       14 |  0.189 | 0.053 | 0.329 |                     0.786 |
| gradient boosting                     | top-20 mean 90d change      |       14 |  0.165 | 0.119 | 0.218 |                     1.000 |
| gradient boosting                     | top-20, new picks every 90d |       14 |  0.167 | 0.103 | 0.235 |                     0.929 |
| logistic regression + offers          | top-20 mean 90d change      |       14 |  0.249 | 0.099 | 0.390 |                     0.786 |
| logistic regression + offers          | top-20, new picks every 90d |       14 |  0.240 | 0.093 | 0.398 |                     0.786 |
| gradient boosting + offers            | top-20 mean 90d change      |       14 |  0.215 | 0.158 | 0.269 |                     1.000 |
| gradient boosting + offers            | top-20, new picks every 90d |       14 |  0.202 | 0.131 | 0.274 |                     1.000 |
| logistic regression + events          | top-20 mean 90d change      |       14 |  0.196 | 0.087 | 0.315 |                     0.714 |
| logistic regression + events          | top-20, new picks every 90d |       14 |  0.202 | 0.075 | 0.336 |                     0.857 |
| gradient boosting + events            | top-20 mean 90d change      |       14 |  0.154 | 0.105 | 0.205 |                     1.000 |
| gradient boosting + events            | top-20, new picks every 90d |       14 |  0.141 | 0.088 | 0.200 |                     0.857 |
| logistic regression + offers + events | top-20 mean 90d change      |       14 |  0.249 | 0.112 | 0.384 |                     0.786 |
| logistic regression + offers + events | top-20, new picks every 90d |       14 |  0.239 | 0.094 | 0.399 |                     0.786 |
| gradient boosting + offers + events   | top-20 mean 90d change      |       14 |  0.214 | 0.151 | 0.280 |                     1.000 |
| gradient boosting + offers + events   | top-20, new picks every 90d |       14 |  0.226 | 0.154 | 0.302 |                     0.929 |


## Per month: macro F1

| month   |   always flat |   gradient boosting |   gradient boosting + events |   gradient boosting + offers |   gradient boosting + offers + events |   logistic regression |   logistic regression + events |   logistic regression + offers |   logistic regression + offers + events |   repeat last change (30d) |
|:--------|--------------:|--------------------:|-----------------------------:|-----------------------------:|--------------------------------------:|----------------------:|-------------------------------:|-------------------------------:|----------------------------------------:|---------------------------:|
| 2025-08 |         0.286 |               0.467 |                        0.457 |                        0.466 |                                 0.460 |                 0.399 |                          0.424 |                          0.386 |                                   0.416 |                      0.500 |
| 2025-09 |         0.281 |               0.438 |                        0.420 |                        0.426 |                                 0.412 |                 0.407 |                          0.406 |                          0.398 |                                   0.403 |                      0.505 |
| 2025-10 |         0.270 |               0.434 |                        0.419 |                        0.437 |                                 0.420 |                 0.397 |                          0.401 |                          0.392 |                                   0.401 |                      0.473 |
| 2025-11 |         0.274 |               0.442 |                        0.413 |                        0.447 |                                 0.420 |                 0.430 |                          0.435 |                          0.441 |                                   0.447 |                      0.501 |
| 2025-12 |         0.272 |               0.441 |                        0.400 |                        0.463 |                                 0.429 |                 0.462 |                          0.465 |                          0.469 |                                   0.473 |                      0.494 |
| 2026-01 |         0.263 |               0.475 |                        0.429 |                        0.511 |                                 0.473 |                 0.460 |                          0.465 |                          0.474 |                                   0.479 |                      0.499 |
| 2026-02 |         0.174 |               0.351 |                        0.327 |                        0.389 |                                 0.360 |                 0.289 |                          0.292 |                          0.319 |                                   0.330 |                      0.382 |
| 2026-03 |         0.161 |               0.324 |                        0.326 |                        0.370 |                                 0.355 |                 0.305 |                          0.313 |                          0.347 |                                   0.353 |                      0.391 |
| 2026-04 |         0.154 |               0.327 |                        0.305 |                        0.367 |                                 0.349 |                 0.320 |                          0.315 |                          0.366 |                                   0.363 |                      0.428 |
| 2026-05 |         0.259 |               0.473 |                        0.451 |                        0.496 |                                 0.480 |                 0.420 |                          0.419 |                          0.435 |                                   0.436 |                      0.317 |
| 2026-06 |         0.272 |               0.431 |                        0.414 |                        0.474 |                                 0.455 |                 0.490 |                          0.487 |                          0.506 |                                   0.507 |                      0.476 |
| 2026-07 |         0.283 |               0.386 |                        0.420 |                        0.360 |                                 0.375 |                 0.472 |                          0.474 |                          0.427 |                                   0.425 |                      0.479 |
| 2026-08 |         0.288 |               0.393 |                        0.382 |                        0.333 |                                 0.333 |                 0.443 |                          0.447 |                          0.423 |                                   0.427 |                      0.456 |
| 2026-09 |         0.291 |               0.317 |                        0.372 |                        0.318 |                                 0.327 |                 0.489 |                          0.501 |                          0.490 |                                   0.494 |                      0.455 |


## Logistic regression: features pushing toward up (+) or down (-), last fold

|                     |   up minus down coef |
|:--------------------|---------------------:|
| no_potion           |               -0.579 |
| elve_demand_chg     |               -0.376 |
| kind_mega           |               -0.320 |
| kind_neon           |               -0.250 |
| rarity_legendary    |               -0.250 |
| pet_dn_14           |               -0.185 |
| rarity_ultra rare   |               -0.174 |
| ev_mention_30       |               -0.106 |
| last_change         |                0.248 |
| rarity_uncommon     |                0.287 |
| elve_kind_demand_14 |                0.399 |
| elve_offer_7        |                0.439 |
| days_since_change   |                0.452 |
| kind_default        |                0.570 |
| elve_demand_7       |                0.788 |
| age_days            |                0.906 |