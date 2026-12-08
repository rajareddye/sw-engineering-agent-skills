---
name: product-architecture-guide
description: "Generate a source-grounded architecture learning guide (Markdown + inline PlantUML) and a companion machine-checkable architecture rules file (YAML) for CODE_REPO and PAL_REPO. Use when: onboarding to PRODUCT, explaining PRODUCT/PAL layering, CMake dependency boundaries, or the async ProjType81/ProjType03/ProjType05/Future/ProjType04/ProjType44 flow."
argument-hint: "Optional guide file name (default: PRODUCT_ARCHITECTURE_LEARNING_GUIDE.md); rules file is always skills/product-code-review/rules/architecture_rules.yaml"
---

# PRODUCT Architecture Guide

Create an architecture-focused learning guide for the `CODE_REPO` and `PAL_REPO` repositories, plus a companion YAML file that holds every checkable architecture rule found while writing it.

## Source locations

Work from the workspace root. The two repositories are the directories `CODE_REPO/` and `PAL_REPO/` directly under it; search and cite paths relative to the workspace root (for example `CODE_REPO/src/domain/...`), and do not read from any other copy.

## Grounding rules

Read and follow [ground-and-explain](../ground-and-explain/SKILL.md) for every explanation: search the workspace for each referenced symbol, cite its real definition, and never describe behavior from general knowledge.

## Output

- Write one Markdown file at the workspace root. Use the file name given in the chat input; otherwise use `PRODUCT_ARCHITECTURE_LEARNING_GUIDE.md`. If the file already exists, update it rather than creating a duplicate.
- Include inline PlantUML diagrams (` ```plantuml ` fenced blocks with `@startuml` / `@enduml`).
- Also write `skills/product-code-review/rules/architecture_rules.yaml` (see [Architecture rules file](#architecture-rules-file)). If it already exists, update it in place and keep existing rule IDs stable.
- The guide explains and teaches; the rules file is the single place where each checkable rule is stated. In the guide, refer to a rule by its ID (for example `ARCH-PRODUCT-003`) instead of restating it as a separate normative sentence.

## Focus areas

- How `CODE_REPO` separates:
  - Domain logic and request orchestration
  - Application and platform adapters
  - Generated service bindings
  - Shared utilities and concurrency infrastructure
- How `PAL_REPO` exposes PAL and application contracts through public headers and exported CMake targets
- How platform-specific code depends on PAL abstractions without introducing reverse dependencies
- How asynchronous work flows through:
  - `ProjType81`
  - `ProjType03`
  - `ProjType05`
  - `Future`
  - `ProjType04`
  - `ProjType44`
- How CMake targets enforce `PUBLIC`, `PRIVATE`, and `INTERFACE` dependency boundaries

## Representative components

Use at least these as anchors:

- `ApplicationFacade`
- `ProjType03`
- `ProjType05`
- PAL `Future`
- PRODUCT utility CMake targets
- PRODUCT PAL application targets

## End-to-end trace

Explain the architecture as a connected system, not as isolated classes. Trace at least one representative request from the public application-facing API through orchestration, asynchronous execution, PAL interaction, and completion.

## Per-claim requirements

For each important claim:

- Cite the relevant repository-relative file and symbol
- Explain the component's responsibility
- Describe its dependencies and callers
- Clarify why the design uses that abstraction
- Distinguish generated code from handwritten code
- Clearly label any inference that is not directly established by the source (for example, prefix with **Inference:**)

## Required diagrams

1. Repository and component boundaries
2. Compile-time dependency direction
3. A representative asynchronous request sequence
4. Ownership and lifetime of futures, handles, and registered operations

## Developer use cases from requirements (mandatory when a requirements YAML is given)

Cover **every** runtime use case of the runtime-sequence chapter of the given requirements YAML
(all sub-headings, none skipped). Each gets a reference-style PlantUML diagram (or a shared one
when two use cases are one flow), the requirement IDs realized, `file:line` sources and a gap list.
Add a coverage table mapping every sub-heading to its guide section. Trace the code before
drawing; label anything not read as "unverified", never as absent.

## PlantUML style (mandatory)

Every sequence diagram must follow [reference/usecase_puml_reference.md](reference/usecase_puml_reference.md) exactly in style and level of detail. Read it before drawing. Rules taken from it:

- Fenced ` ```plantuml ` block; `@startuml <snake_case_use_case_name>` matching the `##` heading of the use case; `hide footbox`; no `!pragma`, skinparam or colors.
- One `box "<Layer>" ... end box` per layer, in call order (for example Domain Layer, Utilities Layer, Platform Abstraction Layer). Platform and generated code get their own box. Inside a box, one `participant "<module>" as <camelCaseAlias>` per module; a module that appears in two layers is a separate participant per layer. PAL interfaces are shown as a bold participant (`"**sys**"`).
- Developer-level messages: label each arrow with the real call as written in code (`Class::method(args)`, `object->method(args)`), using the exact symbol names found in the source, never prose such as "downloads the file".
- Returns are `-->` and name the returned value, or `void / throw Exception` when the call can throw. Show who is the caller (`->`) and the response (`-->`) for every call.
- Thread hand-over is explicit: `ProjType81::run()` to the pool participant, then `create <participant>` followed by `pool -> worker : start`, then the pool returns.
- Loops, retries and alternatives use `group <name>` ... `end`; show handles (`ProjType04`, `Future`) being returned and later `get()`-ed.
- Name participants and messages after real symbols and verify each against the code; label unverified steps in a note as **Inference:**.
- Use this style for the asynchronous request sequence and the ownership/lifetime flow. Component and dependency-direction diagrams may use component or package syntax but stay uncolored and follow the same naming rules.
- Put one use case per diagram, with the guide text citing the files behind each message below it.

## Audience and structure

Write for a developer who is new to both repositories:

1. Start with a concise mental model.
2. Introduce terminology before using it.
3. Progress from the high-level architecture to concrete code paths.

## Architecture rules file

Output: `skills/product-code-review/rules/architecture_rules.yaml`, next to the hand-curated `rulebook.yaml`. This file holds only facts derived from the code (CMake and includes first, guide prose second). Lessons learnt and judgment checks belong in `rulebook.yaml`, which points here with `architecture_rule: ARCH-PRODUCT-xxx` instead of restating a fact. Update in place; keep IDs stable and never reuse or renumber them.

Use the existing file as the schema reference. Top level: `schema_version`, `baseline` (commit of each repository the rules were checked against), `rules`. Each rule:

- `id`, `category`, `statement` (one short imperative sentence), `severity` (`blocker|major|minor`), `status` (`active|violated|deprecated|superseded`; a retired rule gets `superseded_by` or a reason), `basis` (`cmake|code|guide-verified|guide-inference`), `guide_anchor` (heading text, never a section number), `check`, `evidence`, optional `review_hint`, and `known_violations` for `violated` rules.
- `check.method` is one of:
  - `include-grep`: `pattern` (Python regex, applied per line), `paths` (globs from the workspace root), optional `exclude_paths`. Passes when nothing matches. Always exclude generated code and tests unless the rule is about them.
  - `cmake-target`: `file`, `target`, `command` (`target_link_libraries` or `target_include_directories`) and `expect` with exact `public`/`private`/`interface` lists. CMake variables stay literal, for example `${STACK_DEPENDENT_LIBS}`.
  - `manual`: only when no search can verify it; give `examples` (files a reviewer must open).

Derivation steps:

1. Walk every `target_link_libraries` and `target_include_directories` in both repositories' CMake files and record one `cmake-target` rule per handwritten target, including its scopes.
2. Turn each "X never includes/links/creates Y" claim into an `include-grep` rule and run its pattern against the code.
3. Keep rules that the code violates: set `status: violated` and list each offending file (or the CMake fact) in `known_violations`. Never weaken or drop a rule because it fails.
4. Use `manual` sparingly; extension procedures and ownership claims are typical.

Validation (mandatory): run `python3 skills/product-architecture-guide/scripts/check_architecture.py` from the workspace root. It validates required fields, enums and duplicate IDs, runs every mechanical check, requires `active` rules to pass and `violated` rules to fail exactly at `known_violations`, and reports baseline drift (`--update-baseline` rewrites the commits). Do not finish until it exits 0. Final answer: counts per category and per basis, violated rules, and candidates you dropped as likely false positives.
