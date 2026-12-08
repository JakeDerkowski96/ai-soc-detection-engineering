---
title: "ADR 0005: Sanitise data published to GitHub Pages"
description: "Decision record: Sanitise data published to GitHub Pages."
type: adr
status: draft
owner: human
tags:
  - adr
updated: 2026-12-07
---
# ADR 0005: Sanitise data published to GitHub Pages

**Status:** Accepted

## Context

Pages sites are public even for private repositories on most plans. The dashboard shows Jira items and validation results.

## Decision

The Pages build allowlists Jira fields, aliases tenant names with a salted hash, renders with `textContent` only, and allows `https` links only ([[lab/safety-controls]]).

## Consequences

- Safe by default; some detail is lost on the public page.
- Teams with private Pages can relax aliasing deliberately.

## Alternatives considered

- Publish raw Jira data: rejected.
- No dashboard: rejected (the progress view is a goal).
