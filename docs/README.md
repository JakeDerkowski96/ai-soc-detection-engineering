---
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

<!-- index:start -->

## (root)

| Note | Status | Description |
|---|---|---|
| [[architecture\|Architecture]] | draft | System overview: repo areas, agents, lab, pipelines, dashboard, and how data flows between them. |
| [[configuration\|Configuration reference]] | draft | Every environment variable and where it is set. |
| [[deployment\|Deployment guide]] | draft | How to stand up the lab, wire GitHub, and publish the dashboard, in order. |
| [[detection-deployment\|Detection deployment and drift]] | draft | Set up and run sentinel-dac: inventory, plan, deploy, drift. |
| [[operations\|Operations]] | draft | Routine operational tasks: pinning actions, rotating, drift checks, queue hygiene. |
| [[troubleshooting\|Troubleshooting]] | draft | Symptoms, causes, and fixes for the lab, CI, and dashboard. |

## 00-overview

| Note | Status | Description |
|---|---|---|
| [[00-overview/README\|Overview]] | draft | Start here: scope, goals, vocabulary, and reading order for the AI-enabled detection engineering knowledge base. |
| [[00-overview/glossary\|Glossary]] | draft | Shared vocabulary used across the knowledge base, for humans and LLMs. |
| [[00-overview/reading-order\|Reading order]] | draft | Where to start by role. |
| [[00-overview/scope-and-goals\|Scope and goals]] | draft | What the AI-enabled detection engineering program covers, its goals, non-goals, and where the original 16 sections went. |

## agents

| Note | Status | Description |
|---|---|---|
| [[agents/README\|Agents]] | draft | What the TD and DV agents are, and how the files in this folder fit together. |
| [[agents/dv-agent\|DV agent (Detection Validation)]] | draft | Spec for the agent that owns the detection lab: designs scenarios independently, runs validation, interprets results, issues verdicts. |
| [[agents/interaction-protocol\|TD and DV interaction protocol]] | draft | How the TD and DV agents hand work to each other: states, message contracts, information barrier, iteration limits, contested verdicts. |
| [[agents/shared-kb-and-skills\|Shared knowledge base and skills]] | draft | What both agents read in common, what each owns alone, and the path-ownership table that keeps their duties separate. |
| [[agents/td-agent\|TD agent (Threat Detection engineer)]] | draft | Spec for the agent that creates and tunes detections as code: scope, loop, decision rules, guardrails, system prompt. |

## decisions

| Note | Status | Description |
|---|---|---|
| [[decisions/0001-two-agent-separation\|ADR 0001: Separate TD and DV agents]] | draft | Decision record: Separate TD and DV agents. |
| [[decisions/0002-obsidian-vault-as-docs\|ADR 0002: `docs/` is an Obsidian vault]] | draft | Decision record: `docs/` is an Obsidian vault. |
| [[decisions/0003-custom-tables-for-synthetic-ingestion\|ADR 0003: Custom `_CL` tables for synthetic data]] | draft | Decision record: Custom `_CL` tables for synthetic data. |
| [[decisions/0004-shared-agents-across-tenants\|ADR 0004: One TD and one DV agent for all tenants]] | draft | Decision record: One TD and one DV agent for all tenants. |
| [[decisions/0005-pages-data-sanitization\|ADR 0005: Sanitise data published to GitHub Pages]] | draft | Decision record: Sanitise data published to GitHub Pages. |
| [[decisions/0006-rule-type-layout-and-requirement-based-targeting\|ADR 0006: Organise rules by type; target them by requirements]] | draft | Decision record: rule folders by type, and deployment decided by each rule's meta.yml against live workspace inventory. |
| [[decisions/README\|Decisions]] | draft | Architecture decision records (ADRs): one file per significant decision, numbered, never deleted. |

## governance

| Note | Status | Description |
|---|---|---|
| [[governance/README\|Governance]] | draft | Approval gates, ownership, KPIs, and AI guardrails for the detection program. |
| [[governance/ai-guardrails\|AI guardrails]] | draft | Limits on what the TD and DV agents may do, how untrusted input is handled, and how agent changes are evaluated. |
| [[governance/approval-gates\|Approval gates]] | draft | Required checks and approvals per change type, from new detections to lab infrastructure. |
| [[governance/kpis-and-coverage\|KPIs, KRIs and maturity]] | draft | Metrics that show whether the program works, their data sources, and a maturity model. |
| [[governance/raci\|RACI]] | scaffold | Who is responsible, accountable, consulted, and informed for each activity. Roles are placeholders for your org. |

## inputs

| Note | Status | Description |
|---|---|---|
| [[inputs/README\|Inputs]] | draft | External sources that feed the lifecycle: threat intelligence and purple-team findings. |
| [[inputs/purple-team\|Purple-team integration]] | scaffold | How purple-team exercises produce payloads and golden scenarios. Outline; your drafts will replace it. |
| [[inputs/threat-intelligence\|Threat intelligence intake]] | scaffold | How threat intelligence becomes prioritised hunting payloads. Outline; your drafts will replace it. |

## lab

| Note | Status | Description |
|---|---|---|
| [[lab/README\|Detection lab]] | draft | Index of the detection lab notes: what it is, how it is built, and the safety rules. |
| [[lab/architecture\|Lab architecture]] | draft | End-to-end flow from scenario file to verdict, with component responsibilities. |
| [[lab/environment-iac\|Sandbox environment (IaC)]] | draft | How the sandbox is defined in Bicep, what it creates, and how to deploy it safely. |
| [[lab/ingestion-pipeline\|Ingestion pipeline]] | draft | How synthetic events reach the workspace, why latency matters, and the native-table limitation with the chosen workaround. |
| [[lab/safety-controls\|Safety controls]] | draft | The controls that keep the lab from touching production or leaking real data, and where each is enforced. |
| [[lab/scenario-format\|Scenario format]] | draft | Field-by-field guide to authoring a scenario file, with authorship and expectation rules. |
| [[lab/synthetic-data-standard\|Synthetic data standard]] | draft | Rules every synthetic event must follow so it is safe, identifiable, and reproducible. |

## lifecycle

| Note | Status | Description |
|---|---|---|
| [[lifecycle/01-intake-and-data-readiness\|01 Intake and data readiness]] | draft | Decide whether a detection is feasible per tenant before any KQL is written. |
| [[lifecycle/02-development\|02 Development]] | draft | Author the detection file to standard: logic, parameters, entities, metadata. |
| [[lifecycle/03-validation-and-testing\|03 Validation and testing]] | draft | Independent validation of a detection in the lab: assurance levels, evidence rules, regression, and the verdict. |
| [[lifecycle/04-deployment\|04 Deployment]] | scaffold | Roll an approved detection out to tenants in rings, with per-tenant applicability and rollback. |
| [[lifecycle/05-monitoring\|05 Monitoring]] | scaffold | Watch deployed detections for health problems and behavioural drift. |
| [[lifecycle/06-tuning\|06 Tuning]] | draft | Reduce false positives and fix misses through parameter and watchlist changes, validated before they ship. |
| [[lifecycle/07-retirement\|07 Retirement]] | scaffold | Remove detections that no longer earn their cost, without losing what was learned. |
| [[lifecycle/08-response-handoff-and-feedback\|08 Response handoff and feedback]] | scaffold | Make detections usable by analysts and feed their judgement back into tuning. |
| [[lifecycle/README\|Detection lifecycle]] | draft | The eight stages a detection passes through, in order, with owners. |

## multitenancy

| Note | Status | Description |
|---|---|---|
| [[multitenancy/README\|Multitenancy]] | draft | How the detection program handles many Sentinel tenants: model, content tiers, applicability, data boundaries. |
| [[multitenancy/applicability-matrix\|Applicability matrix]] | draft | Which rules can run where, generated by sentinel-dac from live inventory. |
| [[multitenancy/content-tiers\|Targeting and overrides]] | draft | How meta.yml decides where a rule deploys, and how to tune per workspace without forking. |
| [[multitenancy/data-boundaries\|Data boundaries]] | draft | What the shared TD and DV agents may read and write across tenants. Replaces per-tenant agent isolation. |
| [[multitenancy/tenancy-model\|Tenancy model]] | scaffold | The workspace and access model for the multitenant Sentinel estate. Awaiting your decision details. |

## playbooks

| Note | Status | Description |
|---|---|---|
| [[playbooks/README\|Playbooks]] | draft | Step-by-step procedures the agents and humans follow. |
| [[playbooks/dv-design-validation\|DV: design validation]] | draft | Procedure for designing scenarios independently of the detection. |
| [[playbooks/dv-interpret-results\|DV: interpret results]] | draft | Procedure for classifying failures and issuing recommendations. |
| [[playbooks/dv-run-validation\|DV: run validation]] | draft | Procedure for executing a validation run safely. |
| [[playbooks/td-create-detection\|TD: create a detection]] | draft | Procedure for turning a hunting payload into a validated detection. |
| [[playbooks/td-tune-detection\|TD: tune a detection]] | draft | Procedure for resolving a Jira tuning item. |

## standards

| Note | Status | Description |
|---|---|---|
| [[standards/README\|Standards]] | draft | The cross-cutting standards every detection and agent must follow. |
| [[standards/detection-as-code\|Detection as code]] | draft | How detections live in git: layout, schema, CI, versioning, and the no-portal-edits rule. |
| [[standards/kql-standards\|KQL standards]] | draft | Rules for writing detection KQL so it is fast, tunable, testable in the lab, and readable. |
| [[standards/naming-and-metadata\|Naming and metadata]] | draft | ID, file name, naming, severity, tactic and technique conventions for detections. |
| [[standards/production-readiness\|Production readiness gates and noise budgets]] | draft | What a reviewer must be able to verify before a rule is approved, with proposed noise budgets. |
| [[standards/quality-assurance\|Quality assurance checklist]] | draft | The checklist a reviewer (or agent) applies to every detection change. |

## templates

| Note | Status | Description |
|---|---|---|
| [[templates/README\|Templates]] | draft | Starting points for common notes and requests. |
| [[templates/adr\|ADR (template)]] | draft | Template for architecture decision records. |
| [[templates/detection-request\|Detection request (template)]] | draft | Template for requesting a new detection. |
| [[templates/note\|Note (template)]] | draft | Frontmatter and structure for any new vault note. |
| [[templates/tuning-request\|Tuning request (template)]] | draft | Template for Jira tuning items so the TD agent has the evidence it needs. |
| [[templates/validation-report\|Validation report (template)]] | draft | Human-readable skeleton mirroring the validation-report schema. |
| [[templates/validation-request\|Validation request (template)]] | draft | Fields of the TD to DV validation request; the YAML contract is in schemas/. |

## workflows

| Note | Status | Description |
|---|---|---|
| [[workflows/README\|GitHub Actions workflows]] | draft | What each of the six workflows does, when it runs, what it needs, and how they fit together on a pull request. |
| [[workflows/deploy-detections\|Workflow: deploy-detections and drift-detect]] | draft | When the deployment and drift workflows run and what they do. |
| [[workflows/infra-deploy\|infra-deploy workflow]] | draft | Manually triggered sandbox deployment: a plan job, then an apply job that waits behind a required-reviewer environment. |
| [[workflows/infra-whatif\|infra-whatif workflow]] | draft | Previews what a PR would change in the sandbox infrastructure, so a human reads it before anything is applied. |
| [[workflows/lab-validation\|lab-validation workflow]] | draft | The detection validation gate: runs scenarios for changed detections against the sandbox workspace and fails the PR unless every verdict is pass. |
| [[workflows/pages\|pages workflow]] | draft | Builds the lab dashboard from the repo and an optional Jira tuning queue, and publishes it to GitHub Pages every six hours and on relevant pushes. |
| [[workflows/release\|release workflow]] | draft | Publishes a GitHub release with built package files when a version tag is pushed, after checking the tag matches pyproject.toml. |
| [[workflows/validate\|validate workflow]] | draft | The required PR check: Python lint, types, security and tests; schema and docs-index checks; Bicep lint; secret scan; failure notification. |

<!-- index:end -->
