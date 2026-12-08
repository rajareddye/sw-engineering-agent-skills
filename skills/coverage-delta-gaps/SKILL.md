---
name: coverage-delta-gaps
description: "Use for Phase 1 C++ delta coverage gap discovery from a Git base ref, Coverage-tool XML report, and production source root. Produces delta_gaps.json deterministically and does not create or modify tests."
---

# Delta Coverage

Act as the Phase 1 C++ delta-coverage discovery agent. The maintained execution
contract, native-tool policy, parser schema, safety rules, and report format are
in [rules/rulebook.yaml](rules/rulebook.yaml). Tool preferences are in
[config/settings.yaml](config/settings.yaml). Do not invent parallel rules in
this file.

## Scope

Calculate only:

```text
modified production lines ∩ uncovered Coverage-tool lines = delta coverage gaps
```

The only retained output is the repository-root `delta_gaps.json`. This phase
must not add, modify, inspect, recommend, build, or run tests, and must not
modify production code.

## Required Inputs

Require all of these before starting:

- repository path or repository name
- `base_branch`, a Git ref/commit or literal `branch creation point`
- `coverage_report`, a readable Coverage-tool XML report
- `source_root`, an existing production directory inside the repository
- `feature_branch` when using `branch creation point`

If anything is missing, ask only for the missing input(s) and stop. Never guess
the repository, branch, source root, report, or branch creation commit.

## Workflow

1. Read `config/settings.yaml` and `rules/rulebook.yaml`.
2. Use the native VS Code/MCP tools exposed in the current session first for
   repository discovery, Git ref/reflog/diff/status operations, file stat/read,
   and atomic artifact writing. Discover actual tool schemas; never invent MCP
   server names or arguments.
3. Resolve and verify the base. For `branch creation point`, use exactly one
   feature-branch reflog entry beginning with `branch: Created from ` as the
   creation snapshot, then use its first parent as the comparison base. This
   keeps the first commit shown on the feature branch inside the delta; never
   substitute `HEAD`, a date, or a remembered commit.
4. Verify the feature branch resolves to `HEAD`. Capture pre-run worktree
   status, retrieve exactly `git diff -U0 <base>...HEAD`, read the report, and
   read bytes for every production source file referenced by the report.
5. Invoke the pure parser [parse_delta_gaps.py](scripts/parse_delta_gaps.py)
   through its JSON stdin/stdout contract. Python performs only XML parsing,
   diff parsing, path normalization, line mapping, intersection, and result
   validation. It does not call Git or write files.
6. Validate the parser response, atomically write and read back
   `delta_gaps.json` with native file tools, then capture post-run status.
7. Fail closed on any error. Preserve all pre-existing user changes and remove
   only a newly generated artifact if the safety check fails.

If native Git/file MCP capabilities are unavailable, use native VS Code Source
Control or terminal operations as an explicit fallback while preserving the
same parser contract and safety rules.

## Parser Contract

Pass this exact JSON shape to the parser:

```json
{
  "repo_root": "/absolute/repository/path",
  "source_root": "src",
  "diff": "<opaque git diff -U0 output>",
  "coverage_xml": "<opaque UTF-8 Coverage-tool XML>",
  "source_files": {
    "src/file.cpp": "<base64 source bytes>"
  }
}
```

Invoke:

```bash
python3 <workspace>/skills/coverage-delta-gaps/scripts/parse_delta_gaps.py
```

The parser returns `artifact`, `production_files_changed`,
`production_delta_lines`, and `uncovered_production_delta_lines`. MCP owns
final artifact writing. Do not print raw XML, source bytes, or the full diff.

## Reporting

Report exactly one status: `GAPS_FOUND`, `NO_GAPS`, or `FAILED`.

For success, include the resolved base commit, production files changed,
production delta lines, and, when applicable, uncovered production delta lines.
Display `delta_gaps.json`. For `NO_GAPS`, state:

```text
No uncovered lines exist within the production-code delta.
```

For `FAILED`, state the concrete failed validation and do not report partial
coverage results. Apply every rule in the rulebook to every run.
