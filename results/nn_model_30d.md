# Neural network vs gradient boosting, top 100 pets: 30-day up/flat/down (offers + news features)

_Window 2023-10-01 to 2026-12-01. Test rows: every predicted variant of the 100 pets with the highest default no-potion value that day, 18 test months. Flat = move under 5%. Neural net: scikit-learn MLP (64, 32), mean fill + missing flags, scaled, early stopping._

| model                               |   accuracy |   macro F1 |   up precision |   up recall |   down precision |   down recall |   log loss |   up avg precision |   up precision @30% recall |   down avg precision |   down precision @30% recall |   top-20 mean 30d change |
|:------------------------------------|-----------:|-----------:|---------------:|------------:|-----------------:|--------------:|-----------:|-------------------:|---------------------------:|---------------------:|-----------------------------:|-------------------------:|
| always flat                         |      0.600 |      0.248 |        nan     |       0.000 |          nan     |         0.000 |      2.767 |              0.226 |                      0.226 |                0.174 |                        0.174 |                  nan     |
| repeat last change (30d)            |      0.561 |      0.512 |          0.393 |       0.719 |            0.396 |         0.539 |      3.036 |              0.349 |                      0.393 |                0.297 |                        0.396 |                    0.072 |
| gradient boosting, all pets (site)  |      0.662 |      0.501 |          0.468 |       0.309 |            0.516 |         0.336 |      0.771 |              0.451 |                      0.495 |                0.482 |                        0.547 |                    0.114 |
| gradient boosting, top 100 only     |      0.642 |      0.488 |          0.453 |       0.298 |            0.478 |         0.341 |      0.897 |              0.417 |                      0.452 |                0.459 |                        0.523 |                    0.089 |
| neural net, top 100 only            |      0.580 |      0.454 |          0.358 |       0.287 |            0.391 |         0.379 |      1.817 |              0.331 |                      0.364 |                0.371 |                        0.437 |                    0.050 |
| average: site boosting + neural net |      0.607 |      0.467 |          0.390 |       0.286 |            0.422 |         0.360 |      0.859 |              0.409 |                      0.419 |                0.457 |                        0.519 |                    0.094 |


## Top-20 picks: how solid is the gain

Mean 30-day change of the picks. *new picks every 30d* counts each bet once (daily picks are held 30 days and overlap); *value >= 0.25* leaves out penny pets, where one step of the list is a huge % move.

| model                               |   top-20 mean 30d change |   top-20 median |   top-20, new picks every 30d |   top-20, value >= 0.25 |   top-20, default only |   top-20, neon only |   top-20, mega only |   universe mean change |
|:------------------------------------|-------------------------:|----------------:|------------------------------:|------------------------:|-----------------------:|--------------------:|--------------------:|-----------------------:|
| always flat                         |                  nan     |         nan     |                       nan     |                 nan     |                nan     |             nan     |             nan     |                  0.012 |
| repeat last change (30d)            |                    0.072 |           0.043 |                         0.086 |                   0.072 |                  0.081 |               0.065 |               0.059 |                  0.012 |
| gradient boosting, all pets (site)  |                    0.114 |           0.067 |                         0.130 |                   0.114 |                  0.106 |               0.087 |               0.080 |                  0.012 |
| gradient boosting, top 100 only     |                    0.089 |           0.052 |                         0.119 |                   0.089 |                  0.086 |               0.074 |               0.067 |                  0.012 |
| neural net, top 100 only            |                    0.050 |           0.030 |                         0.051 |                   0.050 |                  0.059 |               0.049 |               0.050 |                  0.012 |
| average: site boosting + neural net |                    0.094 |           0.052 |                         0.094 |                   0.094 |                  0.081 |               0.070 |               0.070 |                  0.012 |


### Range over months (90%, months resampled 2,000 times)

| model                               | picks                       |   months |   mean |    5% |   95% |   months beating all pets |
|:------------------------------------|:----------------------------|---------:|-------:|------:|------:|--------------------------:|
| repeat last change (30d)            | top-20 mean 30d change      |       18 |  0.072 | 0.045 | 0.098 |                     1.000 |
| repeat last change (30d)            | top-20, new picks every 30d |       18 |  0.086 | 0.056 | 0.116 |                     1.000 |
| gradient boosting, all pets (site)  | top-20 mean 30d change      |       18 |  0.114 | 0.081 | 0.147 |                     1.000 |
| gradient boosting, all pets (site)  | top-20, new picks every 30d |       18 |  0.130 | 0.092 | 0.169 |                     1.000 |
| gradient boosting, top 100 only     | top-20 mean 30d change      |       18 |  0.089 | 0.061 | 0.117 |                     1.000 |
| gradient boosting, top 100 only     | top-20, new picks every 30d |       18 |  0.119 | 0.079 | 0.160 |                     1.000 |
| neural net, top 100 only            | top-20 mean 30d change      |       18 |  0.050 | 0.025 | 0.076 |                     0.833 |
| neural net, top 100 only            | top-20, new picks every 30d |       18 |  0.051 | 0.018 | 0.083 |                     0.778 |
| average: site boosting + neural net | top-20 mean 30d change      |       18 |  0.094 | 0.073 | 0.119 |                     0.944 |
| average: site boosting + neural net | top-20, new picks every 30d |       18 |  0.094 | 0.069 | 0.118 |                     1.000 |


## Per month: macro F1

| month   |   always flat |   average: site boosting + neural net |   gradient boosting, all pets (site) |   gradient boosting, top 100 only |   neural net, top 100 only |   repeat last change (30d) |
|:--------|--------------:|--------------------------------------:|-------------------------------------:|----------------------------------:|---------------------------:|---------------------------:|
| 2025-06 |         0.293 |                                 0.440 |                                0.429 |                             0.403 |                      0.442 |                      0.426 |
| 2025-07 |         0.304 |                                 0.467 |                                0.433 |                             0.424 |                      0.465 |                      0.461 |
| 2025-08 |         0.292 |                                 0.436 |                                0.396 |                             0.400 |                      0.435 |                      0.490 |
| 2025-09 |         0.278 |                                 0.406 |                                0.399 |                             0.412 |                      0.417 |                      0.499 |
| 2025-10 |         0.264 |                                 0.432 |                                0.458 |                             0.451 |                      0.433 |                      0.550 |
| 2025-11 |         0.273 |                                 0.504 |                                0.556 |                             0.516 |                      0.496 |                      0.512 |
| 2025-12 |         0.240 |                                 0.438 |                                0.433 |                             0.447 |                      0.440 |                      0.603 |
| 2026-01 |         0.265 |                                 0.470 |                                0.555 |                             0.521 |                      0.446 |                      0.565 |
| 2026-02 |         0.249 |                                 0.451 |                                0.517 |                             0.503 |                      0.413 |                      0.570 |
| 2026-03 |         0.209 |                                 0.478 |                                0.464 |                             0.510 |                      0.486 |                      0.597 |
| 2026-04 |         0.229 |                                 0.501 |                                0.555 |                             0.541 |                      0.483 |                      0.538 |
| 2026-05 |         0.243 |                                 0.528 |                                0.595 |                             0.575 |                      0.508 |                      0.507 |
| 2026-06 |         0.205 |                                 0.518 |                                0.563 |                             0.557 |                      0.497 |                      0.579 |
| 2026-07 |         0.231 |                                 0.451 |                                0.530 |                             0.488 |                      0.416 |                      0.476 |
| 2026-08 |         0.227 |                                 0.512 |                                0.591 |                             0.591 |                      0.458 |                      0.513 |
| 2026-09 |         0.249 |                                 0.435 |                                0.457 |                             0.432 |                      0.427 |                      0.374 |
| 2026-10 |         0.208 |                                 0.502 |                                0.581 |                             0.529 |                      0.467 |                      0.476 |
| 2026-11 |         0.199 |                                 0.444 |                                0.512 |                             0.486 |                      0.437 |                      0.481 |