from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3, hashlib


def now():
    return datetime.now(timezone.utc).isoformat()


class StoreError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class Store:
    def __init__(self, path, cache):
        root = Path(path).resolve(strict=True)
        if not root.is_dir() or root == Path.home() or root == Path(root.anchor):
            raise ValueError("请选择单个项目目录")
        self.repo = {"name": root.name, "id": 1, "path": str(root)}
        folder = Path(cache)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = folder / (hashlib.sha256(str(root).encode()).hexdigest() + ".sqlite")
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS repository_wikis(repository_id INTEGER PRIMARY KEY,job TEXT,document TEXT)"
            )

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.db)
        try:
            with db:
                yield db
        finally:
            db.close()

    def repository(self, rid):
        if rid != 1:
            raise StoreError("未打开该目录", 404)
        return self.repo

    def check_revision(self, db, repo):
        if repo != self.repo:
            raise StoreError("项目已切换", 409)
