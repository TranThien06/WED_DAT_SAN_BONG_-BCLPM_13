import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "football_booking.db")

def get_db_connection():
    """Returns a SQLite connection with row_factory set to sqlite3.Row for dict access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;") # Enable foreign key constraints in SQLite
    return conn

def execute_query(query, params=(), fetch_all=False, fetch_one=False, commit=False):
    """Executes a query and returns the results or last inserted row ID."""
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
