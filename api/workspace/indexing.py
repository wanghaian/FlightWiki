"""Capture only text sources from one explicitly selected directory."""

import hashlib, os, re
from dataclasses import dataclass
from pathlib import Path
from api.workspace.store import StoreError


class WorktreeChanged(ValueError):
    pass


def files(repo):
    root = Path(repo["path"])
    if not root.is_dir():
        raise StoreError("目录不可用", 404)
    excluded = {
        "vendor",
        "node_modules",
        "venv",
        "dist",
        "build",
        "target",
        "coverage",
        "__pycache__",
        "logs",
        "data",
        "reports",
        "out",
        "generated",
    }
    extensions = set(
        ".py .go .rs .java .kt .cs .js .ts .tsx .jsx .vue .c .cpp .h .swift .rb .php .md .rst .css .html .scala .dart .lua".split()
    )
    result = []
    for folder, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(
            d
            for d in dirs
            if d.lower() not in excluded
            and not d.startswith(".")
            and not Path(folder, d).is_symlink()
            # A nested checkout or worktree is a separate selection boundary.
            and not os.path.lexists(Path(folder, d, ".git"))
        )
        for name in sorted(names):
            p = Path(folder, name)
            if p.is_symlink() or not p.is_file() or p.suffix.lower() not in extensions:
                continue
            if name.startswith(".") or re.search(
                r"secret|credential|password|private[_-]?key|^config[.]|^settings[.]|[.]min[.]",
                name,
                re.I,
            ):
                continue
            result.append(str(p.relative_to(root)))
            if len(result) > 5000:
                raise StoreError("请选取不超过 5000 个源码文件的子目录", 400)
    return sorted(result)


def read_file(repo, relative_path):
    root = Path(repo["path"]).resolve()
    p = (root / relative_path).resolve()
    if not p.is_relative_to(root) or relative_path not in files(repo):
        raise StoreError("该文件不在仓库的可读代码范围内", 403)
    if not p.is_file():
        raise StoreError("文件不存在", 404)
    if p.stat().st_size > 1_000_000:
        raise StoreError("文件超过 1 MB，请在编辑器中查看", 413)
    return p.read_text(encoding="utf-8", errors="replace")


@dataclass
class Snapshot:
    fingerprint: str
    texts: dict[str, str]
    hashes: dict[str, str]
    skipped: list[str]


def snapshot(repo):
    total = 0

    root = Path(repo["path"]).resolve()
    paths = files(repo)

    hashes, texts, skipped = {}, {}, []
    for relative in paths:
        path = root / relative
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise WorktreeChanged("目录在扫描期间变化，请稍后重试")
        try:
            before = path.stat()
            if before.st_size > 1_000_000:
                skipped.append(relative)
                continue
            data = path.read_bytes()
            after = path.stat()
        except OSError as exc:
            raise WorktreeChanged("文件在扫描期间变化，请稍后重试") from exc
        if (before.st_mtime_ns, before.st_size, before.st_ino) != (
            after.st_mtime_ns,
            after.st_size,
            after.st_ino,
        ):
            raise WorktreeChanged("文件在扫描期间变化，请稍后重试")
        total += len(data)
        if total > 64_000_000:
            raise StoreError("源码超过 64 MB，请选择子目录", 400)
        if b"\x00" in data or re.search(
            rb"(?i)BEGIN [A-Z ]*PRIVATE KEY|(?:api[_-]?key|password|secret|access[_-]?token)\s*[:=]\s*['\x22][^'\x22\s]{8,}",
            data,
        ):
            skipped.append(relative)
            continue
        hashes[relative] = hashlib.sha256(data).hexdigest()
        texts[relative] = data.decode("utf-8", errors="replace")
    return Snapshot(
        hashlib.sha256(repr(hashes).encode()).hexdigest(), texts, hashes, skipped
    )
