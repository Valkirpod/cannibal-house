import os
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "house.db")
START_SANITY = 10
DAILY_ACTIONS = 2

_conn: sqlite3.Connection | None = None


def get_db() -> sqlite3.Connection:
    """One shared connection for the whole bot."""
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA foreign_keys=ON")
        init_db(_conn)
    return _conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(f"""
        CREATE TABLE IF NOT EXISTS players (
            user_id   INTEGER PRIMARY KEY,
            souls     INTEGER NOT NULL DEFAULT 0,
            name      TEXT,
            avatar_id TEXT,
            sanity    INTEGER NOT NULL DEFAULT {START_SANITY},
            traits    TEXT NOT NULL DEFAULT '[]',
            status    TEXT NOT NULL DEFAULT 'none'
                      CHECK (status IN ('none', 'outside', 'inside', 'dead')),
            actions_left INTEGER NOT NULL DEFAULT {DAILY_ACTIONS}
        );
        
        CREATE TABLE IF NOT EXISTS house (
            id            INTEGER PRIMARY KEY CHECK (id = 1),
            food          INTEGER NOT NULL DEFAULT 10,
            barricade     INTEGER NOT NULL DEFAULT 10,
            days_survived INTEGER NOT NULL DEFAULT 0
        );
        INSERT OR IGNORE INTO house (id) VALUES (1);
    """)
    conn.commit()


# --- Players ---------------------------------------------------------------

def get_player(user_id: int) -> sqlite3.Row | None:
    return get_db().execute(
        "SELECT * FROM players WHERE user_id = ?", (user_id,)
    ).fetchone()


def save_character(user_id: int, name: str, avatar_id: str) -> None:
    """Create or replace a player's character. Souls are never touched."""
    db = get_db()
    db.execute(
        """
        INSERT INTO players (user_id, name, avatar_id, sanity, traits, status)
        VALUES (?, ?, ?, ?, '[]', 'outside')
        ON CONFLICT(user_id) DO UPDATE SET
            name = excluded.name,
            avatar_id = excluded.avatar_id,
            sanity = excluded.sanity,
            actions_left = excluded.actions_left,
            traits = '[]',
            status = 'outside'
        """,
        (user_id, name, avatar_id, START_SANITY, DAILY_ACTIONS),
    )
    db.commit()


def kill_character(user_id: int) -> None:
    """Clear the character but keep souls."""
    db = get_db()
    db.execute(
        "UPDATE players SET name = NULL, avatar_id = NULL, traits = '[]', status = 'dead' "
        "WHERE user_id = ?",
        (user_id,),
    )
    db.commit()


# --- House ----------------------------------------------------------------

def get_house() -> sqlite3.Row:
    return get_db().execute("SELECT * FROM house WHERE id = 1").fetchone()