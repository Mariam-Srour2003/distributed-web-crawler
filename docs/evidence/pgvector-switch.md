# Switching `lr-dev` to the pgvector image (P13, entry #74)

Mariam asked for this order, stopping at the first failure:
1. a full dump;
2. the switch on the same volume;
3. the proof.

Every step passed. The dump and the count files are in `backups/`,
which is git-ignored and never committed.

## 1. Full dump, restored into a throwaway container

| | |
|---|---|
| Command | `pg_dump -Fc` of database `crawler` in `lr-dev-postgres-1` |
| File | `backups/lr-dev-20261208-1005.dump` |
| Size | **79,404,325 bytes (75.7 MiB)** |
| Restore | `pg_restore` into a throwaway Postgres 16 container on its own volume, removed afterwards |

Row counts, before the dump and after the restore. The two files are
identical: `backups/counts-before.txt` and `backups/counts-restored.txt`.

| Table | Rows |
|---|---:|
| alembic_version | 1 |
| crawl_tasks | 11,461 |
| crawls | 46 |
| dead_letters | 18 |
| document_versions | 3,629 |
| documents | 3,403 |
| extraction_rejects | 88 |
| fetches | 8,391 |
| links | 6,535 |
| listings | 3,403 |
| page_events | 0 |
| pages | 4,426 |
| place_aliases | 510 |
| places | 325 |
| raw_bodies | 4,792 |
| users | 2 |

## 2. The switch

- `docker-compose.yml` now builds `postgres` from
  `docker/postgres.Dockerfile`: `postgres:16-alpine` plus pgvector
  0.8.7.
- The download is checked against a fixed SHA-256 (`PGVECTOR_SHA256`),
  so the build fails rather than take a different file.
- `lr-dev` was started again on its existing volume,
  `lr-dev_postgres-data`. No `down`, no `-v`: only the `postgres`
  container was recreated.

## 3. The proof

- **Same row counts.** `backups/counts-after-switch.txt` is identical
  to the two files above.
- **No warning** in the Postgres log at start: same major version, same
  base image, same data directory.
- **Phase 1 search is identical on the 10 queries** of
  `scripts/spike/search_compare.py`. The JSON output is byte-identical
  before and after the switch; the SHA-256 of both files is
  `8015a3e9bda3ef0531efb7a180dad7cee81bc781d579a561044e27a6e602e2e6`.
  The same hash was measured on the P12 copy.
- **The extension comes from a migration.**
  - `migrations/versions/0005_pgvector.py` runs
    `CREATE EXTENSION IF NOT EXISTS vector`.
  - After it, `alembic_version` is `0005` and `pg_extension` lists
    `vector` 0.8.7.
  - The row counts did not change.

Then migration `0006` (the pipeline tables) was applied when `lr-dev`
was rebuilt for the indexing run (see `docs/architecture/pipeline.md`).
