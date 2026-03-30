import sqlite3
from datetime import datetime

DB_PATH = "trading_bot.db"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                action TEXT,
                ticker TEXT,
                price REAL,
                stop_loss REAL,
                take_profit REAL,
                status TEXT DEFAULT 'pending'
            )
        ''')
        conn.commit()

def log_alert(action: str, ticker: str, price: float, stop_loss: float = None, take_profit: float = None) -> int:
    """Logs the received alert to SQLite and returns the row ID."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO alerts (timestamp, action, ticker, price, stop_loss, take_profit, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (datetime.utcnow().isoformat(), action, ticker, price, stop_loss, take_profit, 'received'))
        conn.commit()
        return cursor.lastrowid

def update_alert_status(alert_id: int, status: str):
    """Updates the status of an alert (e.g., 'executed', 'failed')."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE alerts SET status = ? WHERE id = ?
        ''', (status, alert_id))
        conn.commit()
