#!/usr/bin/env python3
"""Generate the note index in docs/README.md from note frontmatter.

Purpose:    Keep the vault index accurate without hand-editing.
Permissions: Read/write on docs/ only. No network.
Usage:
    python scripts/build_docs_index.py            # rewrite docs/README.md
    python scripts/build_docs_index.py --check    # exit 1 if the index is stale
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import sys
from pathlib import Path

LOG = logging.getLogger("docs-index")
DOCS = Path(__file__).resolve().parents[1] / "docs"
START, END = "<!-- index:start -->", "<!-- index:end -->"
HEADER = """---
title: "Knowledge base index"
description: "Entry point to the Obsidian vault: organisation and a generated note index."
type: folder-index
status: draft
owner: human
tags:
  - index
updated: 2026-12-07
---
# Knowledge base index

This folder is an Obsidian vault and the shared knowledge base for the TD and DV agents.
Open it in Obsidian (`File > Open vault > docs/`) or browse it on GitHub.

Start with [[00-overview/README|Overview]] and [[00-overview/reading-order|Reading order]].
Notes carry frontmatter (`title`, `description`, `type`, `status`, `owner`, `tags`, `updated`);
status is `scaffold`, `draft`, `reviewed`, or `final`. Every folder has a README that
explains its contents. Links use full vault paths because many notes are named README.

"""


def frontmatter(path: Path) -> dict[str, str]:
    """Return simple scalar frontmatter values from a note."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    block = text.split("\n---\n", 1)[0].splitlines()[1:]
    out: dict[str, str] = {}
    for line in block:
        if ":" in line and not line.startswith(" "):
            key, _, val = line.partition(":")
            val = val.strip()
            with contextlib.suppress(ValueError, TypeError):
                val = json.loads(val)
            out[key.strip()] = str(val)
    return out


def build() -> str:
    """Build the index body grouped by top-level folder."""
    groups: dict[str, list[tuple[str, dict[str, str]]]] = {}
    # Sort on the POSIX string: Path ordering is case-insensitive on Windows, which
    # makes the generated index differ between a local run and Linux CI.
    for p in sorted(DOCS.rglob("*.md"), key=lambda q: q.as_posix()):
        rel = p.relative_to(DOCS)
        if rel.as_posix() == "README.md" or rel.parts[0].startswith("."):
            continue
        key = rel.parts[0] if len(rel.parts) > 1 else "(root)"
        groups.setdefault(key, []).append((rel.with_suffix("").as_posix(), frontmatter(p)))
    lines = [START, ""]
    for key in sorted(groups):
        lines += [f"## {key}", "", "| Note | Status | Description |", "|---|---|---|"]
        for link, fm in groups[key]:
            title = fm.get("title", link)
            desc = fm.get("description", "").replace("|", "/")
            lines.append(f"| [[{link}\\|{title}]] | {fm.get('status', '?')} | {desc} |")
        lines.append("")
    lines.append(END)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if docs/README.md is stale")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(message)s")
    target = DOCS / "README.md"
    new = HEADER + build() + "\n"
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != new:
            LOG.error("docs/README.md is stale; run scripts/build_docs_index.py")
            return 1
        LOG.info("docs index is current")
        return 0
    with target.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(new)
    LOG.info("wrote %s", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
