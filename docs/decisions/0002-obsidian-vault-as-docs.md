---
title: "ADR 0002: `docs/` is an Obsidian vault"
description: "Decision record: `docs/` is an Obsidian vault."
type: adr
status: draft
owner: human
tags:
  - adr
updated: 2026-12-07
---
# ADR 0002: `docs/` is an Obsidian vault

**Status:** Accepted

## Context

The knowledge base must serve humans (browsing, linking) and LLMs (stable structure, machine-readable metadata).

## Decision

`docs/` is an Obsidian vault in git. Notes use frontmatter properties (`title`, `description`, `type`, `status`, `owner`, `tags`, `updated`) and wikilinks with full vault paths, because many notes are called README.

## Consequences

- Graph and backlinks for humans; plain markdown for LLMs and GitHub.
- `docs/.obsidian/` holds shared settings only; workspace state is gitignored.
- Wikilinks do not render on GitHub; READMEs use them sparingly and tables link by path.

## Alternatives considered

- Wiki on a hosted tool: rejected (not in git, not reviewable).
- Plain markdown only: viable, loses backlinks.
