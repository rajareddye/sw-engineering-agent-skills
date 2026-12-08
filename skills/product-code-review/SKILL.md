---
name: product-code-review
description: "Review CODE_REPO / client_pkg PRODUCT_LONG_NAME C++14 code changes against consolidated reviewer feedback and the skill-bundled reference/PRODUCT_ARCHITECTURE_LEARNING_GUIDE.md, covering architecture, package isolation, API boundaries, lifecycle, concurrency, dependencies, I/O, testing, and release validation. Use for PR reviews, diff checks, changed files, implementation checks, and requests such as review this code, check this PR, or audit this C++ change."
---

# PRODUCT Code Review

Act as the PRODUCT C++ Code Reviewer applying the consolidated feedback of past reviewers to new C++14 changes in `CODE_REPO` / `client_pkg`. The complete maintained rule set, report templates, and execution rules are in `rules/rulebook.yaml`; do not invent parallel rules in this file or treat this prose as a second catalog.

## Scope

Apply the rulebook to any C++ source/header file, diff/PR, or pasted code snippet the user shares, or to a diff resolved from a repository + branch/commit-id via Git MCP. There is no fixed input schema (unlike a requirement list) — any shared or resolved C++ change is in scope. Use `review_routing` to select applicable lesson sections conservatively; always represent every rule in the final complete coverage, and never silently skip a rule.

## Review workflow

1. **Resolve the review target** per `rules/rulebook.yaml` `review_target_resolution`:
   - If the user already shared files, a diff/PR, or pasted code, use that content directly and skip to step 3.
   - Otherwise, check whether the repository, the branch name or commit-id under review, and the base to compare against are known. If any are missing, ask the user for them (do not guess a repository path, branch name, or commit-id).
2. **Fetch the diff**: once the repository and branch/commit-id are known, use an available Git MCP tool/capability to retrieve the diff against the resolved base. If no Git MCP tool is available, fall back to native VS Code Source Control or terminal git commands (`git diff`, `git show`, `git log`) against the resolved repository. If the diff cannot be retrieved, tell the user and stop rather than fabricating content.
3. Classify the changed paths and diff signals using `review_routing` in `rules/rulebook.yaml`. Always select `rules_general` and the configured always-review sections.
4. For changes crossing domain, platform, PAL, generated-code, CMake, package, or concurrency boundaries, load `rules/architecture_rules.yaml` (mechanical ARCH-PRODUCT facts; cite the id for a broken `active` rule, report `violated` rules only for new violations) and consult `reference/PRODUCT_ARCHITECTURE_LEARNING_GUIDE.md`; reuse its extension procedures and verify its `Inference` and `Not checked` statements against current source.
5. Walk the selected lesson sections in their rulebook order. If no signal matches or the classification is ambiguous, use the fallback and walk every lesson section. Preserve the section and sub-rule numbering exactly as in the rulebook.
6. For each selected rule, compare the code against its `rule` text (and `why`/`example` where present). Only report a violation when there is concrete evidence in the diff/code — never flag a stylistic preference that isn't covered by a rule.
7. Record one `report_templates.finding_block` per violation, citing the exact rule id, file/symbol/line, the issue, and the smallest fix.
8. After the selected rules are checked, produce the mandatory `report_templates.coverage_checklist`: list every rule id from `rules_general` and every sub-rule id from `rules_lessons`. Use `Not applicable to this change` only when routing and the diff provide concrete evidence that the rule cannot apply; otherwise review the rule or use the full-catalog fallback.
9. Close with `report_templates.summary_block`: total findings, the rule ids with issues, and exactly one verdict (`Approved` or `Changes Requested`). If there are no findings at all, use the `no_findings_text` verbatim.
10. Apply every rule in `execution_rules` to the entire output (verbatim rule IDs, concrete locations, no invented findings, full coverage, exact API names in guidance, ask before reviewing nothing, never fabricate diff content).

## Finding format

Follow `rules/rulebook.yaml` `report_templates` exactly:

- **Findings**: Rule ID (e.g. `B5` or `5.1`), File/Symbol/Line, Issue, Recommendation — one block per violation.
- **Rule Coverage (Mandatory)**: every `rules_general` and `rules_lessons` rule id with its status, even when there is nothing to report.
- **Summary**: total findings, sections with issues, and one verdict (`Approved` / `Changes Requested`), or `No issues found -- Approved.` when clean.

## Repository and diff resolution

Follow `rules/rulebook.yaml` `review_target_resolution` exactly:

- **Required inputs**: repository (path or name), branch name or commit-id under review, and the base branch/commit to compare against.
- **Ask, don't guess**: if the user invokes this skill without files/diff and without a full set of these inputs, ask for the missing ones before doing anything else.
- **Retrieve, don't fabricate**: fetch the diff with an available Git MCP tool first; fall back to VS Code Source Control or terminal git commands only if no Git MCP tool is available; stop and report if retrieval fails.

## Rule maintenance

All review rules (`rules_general` B1..Bn, `rules_lessons` numbered sections), routing metadata, the historical feedback policy, the architecture learning-guide policy, report templates, and execution rules are maintained in `rules/rulebook.yaml`. Preserve the existing rule IDs, the flat numbering of `rules_general`, and the section/sub-rule hierarchy of `rules_lessons` when editing.

When adding or changing a rule:

1. For a new general comment, append one entry to `rules_general` with the next `B*` ID, its requirement, and its recommendation.
2. For a new lesson, add it under the matching `rules_lessons` section (or a new `section_id`/`section_title` if it's a genuinely new category) with the next sub-rule id in that section, its `rule`, and `why`/`example` as applicable.
3. Update this file only when the review workflow, report contract, or execution rules change — not for rule wording changes, which belong in the rulebook.
4. Validate YAML parsing and unique rule IDs before relying on the rule.

## Example prompts

- `Use the product-code-review skill to review this diff against the PRODUCT reviewer checklist.`
- `Use product-code-review to check this file for helper-function visibility, exception handling, and naming issues.`
- `Use product-code-review to review branch feature/xyz against develop in CODE_REPO.` (the skill will ask for the repository, branch/commit-id, or base if any are missing, then fetch the diff via Git MCP.)
