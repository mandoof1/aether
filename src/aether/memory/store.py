from pathlib import Path
from datetime import datetime
import json
import sqlite3
from typing import Any
from aether.config import settings


class MemoryStore:
    def __init__(self):
        self.data_dir = Path(settings.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "conversations.db"
        self._init_db()
        self._init_chroma()

    def _init_db(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                user_message TEXT,
                assistant_response TEXT,
                tools_used TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TEXT,
                end_time TEXT,
                summary TEXT
            )
        """)
        conn.commit()
        conn.close()

    def _init_chroma(self):
        self.chroma = None
        try:
            import chromadb
            self.chroma = chromadb.PersistentClient(
                path=str(self.data_dir / "chroma")
            )
            try:
                self.chroma_collection = self.chroma.get_collection("memories")
            except Exception:
                self.chroma_collection = self.chroma.create_collection("memories")
        except ImportError:
            pass

    async def store(self, user_msg: str, assistant_msg: str, tools: dict[str, Any]) -> dict:
        ts = datetime.now().isoformat()
        conn = sqlite3.connect(str(self.db_path))
        cur = conn.execute(
            "INSERT INTO conversations (timestamp, user_message, assistant_response, tools_used) VALUES (?, ?, ?, ?)",
            (ts, user_msg, assistant_msg, json.dumps(tools)),
        )
        row_id = cur.lastrowid
        conn.commit()
        conn.close()

        if self.chroma:
            try:
                self.chroma_collection.add(
                    ids=[str(row_id)],
                    documents=[f"User: {user_msg}\nAssistant: {assistant_msg}"],
                    metadatas=[{"timestamp": ts, "user": user_msg[:100]}],
                )
            except Exception:
                pass

        return {"id": row_id, "timestamp": ts}

    async def search(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        if not self.chroma:
            return self.get_recent(limit)
        try:
            results = self.chroma_collection.query(
                query_texts=[query],
                n_results=limit,
            )
            memories = []
            for i, doc in enumerate(results["documents"][0]):
                memories.append({
                    "content": doc,
                    "metadata": results["metadatas"][0][i],
                    "id": results["ids"][0][i],
                })
            return memories
        except Exception:
            return self.get_recent(limit)

    def get_recent(self, limit: int = 10) -> list[dict[str, Any]]:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM conversations ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]
