# Infrastructure

The environments the tool runs in. This is M0, step 2 of `docs/roadmap.md` ("Set up the environments").

Per decision D4 in `docs/decisions.md` (November 13, 2026), the first environment is local, on the project lead's Mac. Staging and production environments are added when a cloud provider is chosen.

## What the local environment is

| Part | What it is | Where it lives |
| --- | --- | --- |
| Database | PostgreSQL 17 with the pgvector extension (vector search), `pg_trgm` and `unaccent`. Full-text search is built into PostgreSQL. | A Docker container named `lrt-db-1`, defined in `docker-compose.yml`. Its data is in the Docker volume `lrt_lrt-db`. It listens on this computer only: `127.0.0.1`, port 5433. |
| Database password | A random password written once by `setup-local.sh`. | `infra/.env`. Never committed (`.gitignore`). |
| File storage | Content-addressed storage for official texts and source files: each file is stored under the SHA-256 hash of its bytes, once, and never changes. Each official bill text fetched from GovInfo or Congress.gov is stored here as retrieved, with a retrieval record beside it (`api/fetch_text.py`). | The folder `var/objects/` at the repository root, read and written through `infra/object_store.py`, and `var/sources/`, the index of which retrieval record belongs to which text version. Never committed. |
| Backups | A compressed dump of the whole database, daily at 3:15 in the morning, 14 kept. | `var/backups/` at the repository root. Never committed. |
| Model API key | The Anthropic API key. | The file `.lrt-api-key` at the repository root. Given by the project lead; Claude may save it into that file when the lead hands it over (D120). Never committed to GitHub. |
| Claude Max accounts | The project lead's Claude Max logins on this Mac. Not used by default since D157: every analysis call goes to the API key. With `LRT_MODEL_PATH=max` they answer first (D154, `api/max_model.py`). | codecast's saved profiles (`cast accounts ls`). An account other than the machine's own login is used only if it has a stored sign-in (`cast accounts token <name>`, set up by the project lead). |

## Set it up

Requirement: Docker Desktop installed and running (https://docs.docker.com/desktop/setup/install/mac-install/).

In Terminal, from this repository's folder, run this one line:

```
bash infra/setup-local.sh
```

It prints six numbered steps and ends with `LOCAL ENVIRONMENT READY`. If it prints `STOPPED:`, the line after it says what to do. It is safe to run again: it never deletes data and never changes an existing password.

## Everyday commands

Run from the `infra/` folder.

| To do this | Run |
| --- | --- |
| See whether the database is running | `docker compose ps` |
| Stop the database (data is kept) | `docker compose stop` |
| Start it again | `docker compose up -d --wait` |
| Open a database prompt | `docker compose exec db psql -U lrt -d lrt` |
| Back up now | `bash backup-local.sh` |
| Restore a backup into an empty database | `gunzip -c ../var/backups/<file>.sql.gz \| docker compose exec -T db psql -U lrt -d lrt` |
| See which of the API's schema files (`api/schema/`) the database has | `../var/venv/bin/python ../tools/migrate.py` |
| Back up, then apply every schema file the database lacks, once each, in order | `../var/venv/bin/python ../tools/migrate.py --apply` |
| Start the database, the analysis server and the app together, for trying the tool | `bash ../tools/dev.sh`, then open http://127.0.0.1:5173/analyze |
| Check the job queue and stored results against a scratch database | `sh ../api/schema/verify_store.sh` |

The API reaches this database only when started with `LRT_STORE=postgres` (`api/README.md`,
"Running analyses through the database"). It builds its connection from `infra/.env`, or from
`LRT_DATABASE_URL` when that is set, and never prints the password.

Never run `docker compose down -v`. The `-v` deletes the database's data.

## Known limits

1. **Backups share a disk with the database by default.** They protect against a damaged database or a mistake, not against losing the computer. To cover that, set `LRT_BACKUP_DIR` to a synced folder or another disk. In `infra/install-daily-backup.sh` this needs an `EnvironmentVariables` entry in the launchd file; ask Claude to add it once the folder is chosen. This is the project lead's choice and is still open.
2. **If the repository folder is moved or renamed, the daily backup stops**, because launchd holds the old path. Run `bash infra/install-daily-backup.sh` again from the new location.
3. **There is no staging or production environment yet.** Both wait for the cloud decision.
4. **Nothing is encrypted at rest beyond what the Mac's own disk encryption (FileVault) provides.** Encryption of private drafts is an M2 requirement and is built with accounts.

## The hosted environment (D191)

The tool runs on Fly.io, app `legislative-red-team`, in Ashburn, Virginia, at https://legislation.societylibrary.org (D205; also reachable at https://legislative-red-team.fly.dev).

| Part | What it is |
| --- | --- |
| Server | One machine (shared-cpu-2x, 2 GB) running the `Dockerfile` image: `tools/start_hosted.sh` applies any missing schema file, builds the current-law corpus in the background if the disk has none, then serves the pages and the analysis server at one address (`api/serve.py`, the server under `/api`). Settings in `fly.toml`. |
| Disk | Volume `lrt_data`, 20 GB, encrypted, mounted as `var/`, with daily snapshots kept 5 days. |
| Database | Fly Managed Postgres, Developer plan, cluster `lrt-db`. Attaching it set the `DATABASE_URL` secret. |
| Keys | Fly secrets (`fly secrets list --app legislative-red-team` shows names only). Never in the repository. |

To deploy from the project lead's Mac, signed in with `fly auth login`: `fly deploy --app legislative-red-team --ha=false` from the repository root. Fly builds the image on its own builder; it is never given access to GitHub. To open a database prompt: `fly mpg connect <cluster id>` (`fly mpg list` gives the id).
