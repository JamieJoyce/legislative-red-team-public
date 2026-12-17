"""Apply the database schema files that a database does not have yet, once each, in order.

    python3 tools/migrate.py            # list what is applied and what is waiting
    python3 tools/migrate.py --apply    # back up the database, then apply what is waiting
    python3 tools/migrate.py --check    # exit 1 if anything is waiting (for scripts)

Why. The files in api/schema/ (001 to the newest) each change the database once.
Before this, nothing recorded which ones a database had, so adding one meant
checking by hand which tables existed. This keeps a table, schema_file, naming
every file applied and a SHA-256 of its text when it was applied.

Rules it enforces:
  1. Files are applied in number order. Each file and its record go to the
     database in one transaction: a file that fails leaves nothing of itself
     behind and no record, and stops the run; nothing after it runs.
  2. An applied file is never edited: if its text no longer matches the hash
     recorded, the run stops and says which file. A change is a new file.
  3. A database made before this tool has the files but no record of them.
     --adopt-through NNN records 001 to NNN as applied without running them;
     it is used once, by someone who has checked that the database has them.
     Until then, a database that has tables but no record stops every run,
     rather than having 001 applied to it again.
  4. --apply runs infra/backup-local.sh first, unless --no-backup is given
     (for scratch databases only).

Needs psycopg (var/venv), and the database the API uses (api/store.py
`database_url`: LRT_DATABASE_URL, or infra/.env).
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main_checkout():
    """The main checkout, also from a worktree: the backup script and its folder live there."""
    try:
        common = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--git-common-dir'],
                                capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ROOT
    return os.path.dirname(os.path.abspath(os.path.join(ROOT, common)))


SCHEMA = os.path.join(ROOT, 'api', 'schema')
NAME = re.compile(r'^(\d{3})_[a-z0-9_]+\.sql$')

RECORD = """create table if not exists schema_file (
  name        text primary key,
  sha256      text not null,
  applied_at  timestamptz not null default now(),
  adopted     boolean not null default false
)"""


def files(folder=SCHEMA):
    """[(number, name, sha256, text)] for every schema file, in number order."""
    out = []
    for name in sorted(os.listdir(folder)):
        m = NAME.match(name)
        if not m:
            continue
        with open(os.path.join(folder, name), encoding='utf-8') as handle:
            text = handle.read()
        out.append((int(m.group(1)), name, hashlib.sha256(text.encode('utf-8')).hexdigest(), text))
    numbers = [n for n, _, _, _ in out]
    if len(set(numbers)) != len(numbers):
        raise SystemExit('two schema files share a number: %s' % sorted(
            n for n in set(numbers) if numbers.count(n) > 1))
    return out


def plan(available, applied):
    """What to do, given the files and {name: sha256} already recorded.

    Returns (waiting, changed): the files not yet applied, in order, and the
    names of applied files whose text has changed since.
    """
    changed = [name for _, name, sha, _ in available if name in applied and applied[name] != sha]
    waiting = [f for f in available if f[1] not in applied]
    return waiting, changed


def connect():
    sys.path.insert(0, os.path.join(ROOT, 'api'))
    import psycopg
    import store
    return psycopg.connect(store.database_url(), autocommit=True)


def other_tables(conn):
    """How many tables the database has besides the record itself.

    Only real tables count. A hosted database can arrive with views of its
    own: Fly.io's managed PostgreSQL puts its monitoring view pg_stat_monitor
    in public (December 12, 2026), which made a new, empty database look as if
    it already had a schema and stopped the first deploy.
    """
    return conn.execute(OTHER_TABLES_SQL).fetchone()[0]


OTHER_TABLES_SQL = ("select count(*) from information_schema.tables "
                    "where table_schema = 'public' and table_type = 'BASE TABLE' "
                    "and table_name <> 'schema_file'")


def applying(name, sha, text):
    """One query that records the file and applies it, as a single transaction.

    PostgreSQL runs the statements of one query as one transaction; a file's own
    begin (001 to 004 have one) takes in the record before it, and its commit
    ends the whole. So a failure partway leaves neither the file nor the record.
    """
    from psycopg import sql
    record = sql.SQL('insert into schema_file (name, sha256) values ({}, {});\n').format(
        sql.Literal(name), sql.Literal(sha))
    return sql.Composed([record, sql.SQL(text)])


def recorded(conn):
    conn.execute(RECORD)
    return dict(conn.execute('select name, sha256 from schema_file').fetchall())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--adopt-through', type=int, metavar='NNN')
    parser.add_argument('--no-backup', action='store_true')
    args = parser.parse_args(argv)

    available = files()
    with connect() as conn:
        applied = recorded(conn)
        if not applied and args.adopt_through is None and other_tables(conn):
            raise SystemExit('this database has tables but no record of which schema files it has. '
                             'Check which files it has, then run once: '
                             'tools/migrate.py --adopt-through NNN (the last file it has)')
        if args.adopt_through is not None:
            if applied:
                raise SystemExit('this database already records applied files; nothing adopted')
            for number, name, sha, _ in available:
                if number <= args.adopt_through:
                    conn.execute('insert into schema_file (name, sha256, adopted) '
                                 'values (%s, %s, true)', (name, sha))
            applied = recorded(conn)
            print('recorded as already applied: 001 to %03d' % args.adopt_through)

        waiting, changed = plan(available, applied)
        if changed:
            raise SystemExit('applied files have been edited since (make a new file instead): '
                             + ', '.join(changed))
        for _, name, _, _ in available:
            print('%-9s %s' % ('applied' if name in applied else 'WAITING', name))
        if args.check:
            return 1 if waiting else 0
        if not args.apply or not waiting:
            return 0
        if not args.no_backup:
            subprocess.run(['sh', os.path.join(main_checkout(), 'infra', 'backup-local.sh')],
                           check=True)
        for _, name, sha, text in waiting:
            print('applying', name)
            try:
                conn.execute(applying(name, sha, text))
            except Exception as error:
                conn.execute("rollback")
                raise SystemExit('%s failed and was not applied (nothing of it kept): %s'
                                 % (name, error))
        print('applied %d file%s' % (len(waiting), '' if len(waiting) == 1 else 's'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
