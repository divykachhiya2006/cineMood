# CineMood dataset analysis

Each CSV is profiled independently. Duplicates count repeated full-row 64-bit Pandas fingerprints and repeated nonempty IDs across chunks within that file. Missing counts include empty and whitespace-only cells. Inferred types describe observed values. Memory measures decoded string frames before normalization. Rating bins start at the labeled integer, including source zeros. Runtime bins count positive minutes.

## Movies

Source [Kaggle listing](https://www.kaggle.com/datasets/asaniczka/tmdb-movies-dataset-2023-930k-movies).

Version 1121, retrieved 2026-12-14T15:24:24.619561+00:00. License: ODC Attribution License (ODC-By).

### TMDB_movie_dataset_v11.csv

1,557,505 records, 385 duplicate rows, 1,408 repeated IDs. Peak chunk memory 19,499,657 bytes. Cumulative frame memory 2,486,503,628 bytes.

| Column | Inferred type | Missing |
|---|---|---:|
| id | integer | 0 |
| title | string | 27 |
| vote_average | float | 0 |
| vote_count | integer | 0 |
| status | string | 0 |
| release_date | string | 381,001 |
| revenue | integer | 0 |
| runtime | integer | 0 |
| adult | string | 0 |
| backdrop_path | string | 1,180,501 |
| budget | integer | 0 |
| homepage | string | 1,399,034 |
| imdb_id | string | 855,163 |
| original_language | string | 0 |
| original_title | string | 21 |
| overview | string | 369,100 |
| popularity | float | 0 |
| poster_path | string | 576,523 |
| tagline | string | 1,339,746 |
| genres | string | 706,479 |
| production_companies | string | 909,519 |
| production_countries | string | 779,806 |
| spoken_languages | string | 748,882 |
| keywords | string | 1,183,357 |

| Field | Source column | Available rows |
|---|---|---:|
| genres | genres | 851026 |
| language | original_language | 1557505 |
| year | release_date | 1176504 |
| rating | vote_average | 1557505 |
| runtime | runtime | 1557505 |
| poster | poster_path | 980259 |
| backdrop | backdrop_path | 375901 |
| overview | overview | 1188405 |
| keywords | keywords | 374146 |

![movies distributions](dataset-movies-1.png)

## Series

The [TVMaze public show index](https://www.tvmaze.com/api) replaced the inaccessible
Kaggle series listing. TVMaze licenses its API under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
On December 17, 2026, 33 pages yielded 6,932 adapted candidate rows; 6,645
met the catalog's date, identity, status and overview checks. The deterministic
selection retained 5,000 series. The [quality report](data-quality.md) gives
language and metadata coverage. Source pages were transformed to an ignored,
checksummed CSV snapshot; no dataset is committed.
