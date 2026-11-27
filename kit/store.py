"""Тонкая обёртка над sqlite3. В курсовой на её месте стоит репозиторий для SQL Server
(см. большую методичку): интерфейс тот же - execute/query."""
import sqlite3
import threading


class Store:
    def __init__(self, path=":memory:"):
        # веб-фреймворки вызывают обработчики из пула потоков, поэтому соединение разрешено
        # использовать из любого потока, а обращения сериализуются блокировкой
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()

    def execute(self, sql, params=()):
        with self.lock:
            cur = self.db.execute(sql, params)
            self.db.commit()
            return cur

    def insert_many(self, sql, rows):
        with self.lock:
            self.db.executemany(sql, rows)
            self.db.commit()

    def query(self, sql, params=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, params)]

    def close(self):
        self.db.close()
