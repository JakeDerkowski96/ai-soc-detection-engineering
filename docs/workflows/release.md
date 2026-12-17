---
title: "release workflow"
description: "Publishes a GitHub release with built package files when a version tag is pushed, after checking the tag matches pyproject.toml."
type: reference
status: draft
owner: human
tags:
  - workflows
  - release
updated: 2026-12-09
---
# `release`

File: `.github/workflows/release.yml`. Creates a GitHub release. It uses no Azure credentials and does not publish to PyPI.

## Purpose

Turn a version tag into a release with the `sentinel-lab` wheel and source distribution attached and generated release notes.

## Triggers

| Event | Filter |
|---|---|
| `push` of tags | `v*` |

## Permissions

| Scope | Value | Why |
|---|---|---|
| `GITHUB_TOKEN` | `contents: write` | Create the release. The only write permission here |
| Azure identity | none | |
| Secrets | none beyond `GITHUB_TOKEN` | |

## Job

### `release` (10 min)

1. Checkout, Python 3.13.
2. **Verify the tag matches the package version.** Reads `project.version` from `pyproject.toml` and fails unless the tag is exactly `v<version>`. A tag `v0.2.0` with `version = "0.1.0"` stops here.
3. `pip install build && python -m build`, producing `dist/*.whl` and `dist/*.tar.gz`.
4. `gh release create <tag> dist/* --generate-notes --verify-tag`. Notes are generated from merged PRs since the previous release. `--verify-tag` refuses to create a release for a tag that does not exist on the remote.
5. Writes `## Released <tag>` to the run summary.

## How to cut a release

The tag tracks the **package** version in `pyproject.toml`. That is separate from the per-detection semantic versions described in [[standards/detection-as-code]].

```bash
# 1. In a PR: bump version in pyproject.toml, move CHANGELOG [Unreleased] under the new version. Merge.
git switch main && git pull
# 2. Tag the merge commit with an ANNOTATED tag
git tag -a v0.2.0 -m "v0.2.0: <summary>"
git push origin v0.2.0
```

## When it fails

| Symptom | Likely cause | Fix |
|---|---|---|
| "Tag … does not match pyproject version" | Version not bumped, or typo in the tag | Delete the tag (`git push --delete origin <tag>`; `git tag -d <tag>`), fix, retag |
| `gh release create` says the release exists | Tag was re-pushed after a release | Delete the release and tag, then retag |
| Build fails | Packaging error | `pip install build && python -m build` locally |
| 403 creating the release | Workflow token lacks write access | Check Settings > Actions > General > Workflow permissions |

## Warnings

- **Nothing checks that `validate` passed on the tagged commit.** The workflow starts on the tag alone, so a tag on a red or unreviewed commit still publishes. Tag only merge commits whose `validate` run is green.
- **"Annotated tags" is a convention, not a check.** A lightweight tag works. Pushing tags is open to anyone with write access; consider a tag ruleset restricting `v*` to you.
- `pip install build` is unpinned.

Related: [[workflows/README|Workflows overview]], `CHANGELOG.md`.
