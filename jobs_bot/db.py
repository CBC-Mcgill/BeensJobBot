import sqlite3
import time
from typing import List, Optional

from .config import DB_PATH
from .models import Job


def db_init() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS seen_jobs (
            job_key TEXT PRIMARY KEY,
            first_seen_ts INTEGER NOT NULL
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS state (
            k TEXT PRIMARY KEY,
            v TEXT NOT NULL
        )
        """
    )

    conn.commit()
    return conn


def db_get_state(conn: sqlite3.Connection, key: str) -> Optional[str]:
    state = conn.execute("SELECT v FROM state WHERE k = ?", (key,))
    row = state.fetchone()
    return row[0] if row else None


def db_set_state(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO state(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
        (key, value),
    )
    conn.commit()


def db_is_empty(conn: sqlite3.Connection) -> bool:
    count = conn.execute("SELECT COUNT(*) FROM seen_jobs;")
    return count.fetchone()[0] == 0


def _scoped_key(source_id: str, job_key: str) -> str:
    return f"{source_id}|{job_key}"


def db_mark_seen(conn: sqlite3.Connection, jobs: List[str], source_id: str) -> int:
    now = int(time.time())
    inserted = 0
    with conn:
        for job in jobs:
            scoped_key = _scoped_key(source_id, job)
            try:
                conn.execute(
                    """
                    INSERT INTO seen_jobs(job_key, first_seen_ts) VALUES(?, ?)
                    """,
                    (scoped_key, now),
                )
                inserted += 1
            except sqlite3.IntegrityError:
                pass
    return inserted


def db_filter_new(
    conn: sqlite3.Connection,
    jobs: List[Job],
    source_id: str,
    *,
    legacy_unscoped_keys: bool = False,
) -> List[Job]:
    if not jobs:
        return []

    scoped_keys = [_scoped_key(source_id, job.key) for job in jobs]
    keys = list(scoped_keys)
    if legacy_unscoped_keys:
        keys.extend(job.key for job in jobs)
    query = (
        "SELECT job_key "
        "FROM seen_jobs "
        " WHERE job_key IN ({})".format(",".join("?" * len(keys)))
    )
    existing = set(row[0] for row in conn.execute(query, keys).fetchall())
    new_jobs: List[Job] = []
    for job in jobs:
        scoped_key = _scoped_key(source_id, job.key)
        if scoped_key in existing:
            continue
        if legacy_unscoped_keys and job.key in existing:
            continue
        new_jobs.append(job)
    return new_jobs
