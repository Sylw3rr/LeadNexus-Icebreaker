import sqlite3
import pandas as pd
from datetime import datetime
import os

DB_FILE = "icebreakers.db"

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    return conn

def init_db():
    """Initializes the database with necessary tables."""
    conn = get_connection()
    c = conn.cursor()
    
    # Clients Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Icebreakers Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS icebreakers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            url TEXT,
            icebreaker TEXT,
            model_used TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (client_id) REFERENCES clients (id)
        )
    ''')
    
    conn.commit()
    conn.close()

def add_client(name):
    """Adds a new client if not exists. Returns client_id."""
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO clients (name) VALUES (?)", (name,))
        conn.commit()
        client_id = c.lastrowid
    except sqlite3.IntegrityError:
        # Client already exists, get the id
        c.execute("SELECT id FROM clients WHERE name = ?", (name,))
        client_id = c.fetchone()[0]
    finally:
        conn.close()
    return client_id

def get_clients():
    """Returns a list of dicts: [{'id': 1, 'name': 'ABC'}, ...]"""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name FROM clients ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1]} for r in rows]

def save_result(client_id, url, icebreaker, model_used="gemini"):
    """Saves a generated icebreaker."""
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO icebreakers (client_id, url, icebreaker, model_used)
        VALUES (?, ?, ?, ?)
    ''', (client_id, url, icebreaker, model_used))
    conn.commit()
    conn.close()

def get_history(client_id):
    """Returns a DataFrame of history for a specific client."""
    conn = get_connection()
    df = pd.read_sql_query('''
        SELECT url, icebreaker, created_at 
        FROM icebreakers 
        WHERE client_id = ? 
        ORDER BY id ASC
    ''', conn, params=(client_id,))
    conn.close()
    return df

def delete_history(client_id):
    """Deletes all history for a specific client."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM icebreakers WHERE client_id = ?", (client_id,))
    conn.commit()
    conn.close()
