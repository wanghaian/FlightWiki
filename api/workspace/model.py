"""Deterministic local outlines and an opt-in loopback model adapter."""

import json, re
from xml.sax.saxutils import escape
import httpx


class ModelAdapter:
    def __init__(self, provider, model):
        self.model = model
        self.provider = provider

    async def complete(self, prompt):
        if self.provider == "offline":
            paths = sorted(
                self.paths, key=lambda p: (p.lower() != "readme.md", p.count("/"), p)
            )[:36]
            groups = [paths[i : i + 6] for i in range(0, len(paths), 6)]
            pages = ""
            for i, group in enumerate(groups):
                files = "".join(
                    "<file_path>" + escape(p) + "</file_path>" for p in group
                )
                pages += f'<page id="p{i}"><title>{escape(group[0])} 等 {len(group)} 个文件</title>{files}</page>'
            return f"<wiki_structure><title>源码导览</title><description>文件与符号索引</description><pages>{pages}</pages></wiki_structure>"
        async with httpx.AsyncClient(timeout=85, trust_env=False) as client:
            result = await client.post(
                "http://127.0.0.1:11434/v1/chat/completions",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            result.raise_for_status()
            return result.json()["choices"][0]["message"]["content"]

    async def stream(self, prompt):
        if self.provider != "offline":
            yield await self.complete(prompt)
            return
        sources = json.loads(prompt.split("源码证据（仅提供前200行内片段）：", 1)[1])
        for source in sources:
            lines = source["snippet"].splitlines()
            matches = [
                f"L{i}  {line.strip()[:110]}"
                for i, line in enumerate(lines, 1)
                if re.match(
                    r"^\s*(?:(?:async|export|public|private|static|pub)\s+)*(?:class |function |def |fn |func |interface |const |# )",
                    line,
                )
            ]
            yield (
                "## "
                + source["file_path"]
                + "\n"
                + "\n".join(matches[:16] or [s[:120] for s in lines[:3]])
                + "\n\n"
            )
