import sqlite3
import os
from app.config import DB_PATH

def get_db_connection():
    """Returns a SQLite connection to the configured database path with FK constraints enabled."""
    # Ensure data directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def execute_query(query, params=(), fetch_all=False, fetch_one=False, commit=False):
    """Executes a database query and manages connection lifecycle and transactions."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        if commit:
            conn.commit()
            last_id = cursor.lastrowid
            return last_id
        
        if fetch_one:
            row = cursor.fetchone()
            return dict(row) if row else None
        
        if fetch_all:
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        
        return None
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
