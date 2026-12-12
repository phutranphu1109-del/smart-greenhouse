# F07, F09 / T10, T09 – local SQLite history: the gateway page charts and the forecast read from it.
# Long format (one row per value) keeps the schema fixed when we add new telemetry keys.
import sqlite3
import threading
import time


class History:
    def __init__(self, path):
        # MQTT callbacks, the forecast thread and Flask all use this, hence the lock.
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS telemetry (
                    ts REAL NOT NULL, device TEXT NOT NULL, key TEXT NOT NULL, value REAL);
                CREATE INDEX IF NOT EXISTS idx_tel ON telemetry (device, key, ts);
                CREATE TABLE IF NOT EXISTS events (
                    ts REAL NOT NULL, kind TEXT NOT NULL, detail TEXT);
            """)
            self.db.commit()

    def add(self, device, values, ts=None):
        """Store numeric and boolean values; text (e.g. prediction) goes in as an event when it changes."""
        ts = ts or time.time()
        rows = [(ts, device, k, float(v)) for k, v in values.items()
                if isinstance(v, (int, float, bool))]
        if rows:
            with self.lock:
                self.db.executemany("INSERT INTO telemetry VALUES (?, ?, ?, ?)", rows)
                self.db.commit()

    def series(self, device, key, hours):
        """[(ts, value), ...] for the last `hours`, oldest first."""
        since = time.time() - hours * 3600
        with self.lock:
            cur = self.db.execute(
                "SELECT ts, value FROM telemetry WHERE device=? AND key=? AND ts>=? ORDER BY ts",
                (device, key, since))
            return cur.fetchall()

    def add_event(self, kind, detail="", ts=None):
        with self.lock:
            self.db.execute("INSERT INTO events VALUES (?, ?, ?)", (ts or time.time(), kind, detail))
            self.db.commit()

    def events(self, limit=50, kind=None):
        """Newest first. kind=None returns every kind (watering, alarm, forecast...)."""
        sql = "SELECT ts, kind, detail FROM events"
        args = ()
        if kind:
            sql += " WHERE kind=?"
            args = (kind,)
        with self.lock:
            return self.db.execute(sql + " ORDER BY ts DESC LIMIT ?", args + (limit,)).fetchall()

    def prune(self, keep_days=14):
        """Keep the laptop/Pi disk small; the long-term history lives on CoreIOT."""
        with self.lock:
            self.db.execute("DELETE FROM telemetry WHERE ts < ?", (time.time() - keep_days * 86400,))
            self.db.commit()
