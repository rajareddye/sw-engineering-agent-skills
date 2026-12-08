---
name: regtest-keyword-test-to-scenario
description: >
  Produces a single, human-readable Markdown document with inline PlantUML sequence
  diagrams from a given keyword-driven test framework .robot test file in the CODE_REPO PRODUCT_COMPONENT
  component test suite. The document contains a clear test objective, pre-conditions,
  a sequence diagram, and an explicit expected result. The scope is strictly the
  .robot file and its Resource dependencies; no output.xml or run results are
  consulted. The goal is to answer: "What functionality is this test verifying?"
  Use this skill whenever the user provides a .robot file path or test name and asks
  for a scenario document, "what does this test do", "explain this test", "make a
  scenario doc", "show me the test flow", or similar. Trigger on requests like
  "regtest-keyword-test-to-scenario for X", "generate scenario doc from X.robot", or
  "what does TCASE_N test".
---

# regtest-keyword-test-to-scenario Skill

Produces a **single self-contained Markdown file** with inline PlantUML that clearly
documents what a keyword-driven test framework test case is verifying. The audience is a developer
unfamiliar with the specific test who needs to quickly understand the functionality
under test.

**Architecture:** `keyword_test_to_context.py` uses the keyword-driven test framework 7.x AST API and PyYAML
to parse the `.robot` file and its `Resource` dependencies (2 levels deep), then annotates
steps with rules from `reference/keyword_map.yaml`. It emits structured JSON for the LLM
to turn into the scenario document.

---

## Output

Write the scenario document to the `output_path` provided in the parser JSON. This is
`<input test file directory>/<TEST_NAME>.md`; keep it beside the input `.robot` file.

---

## Step 1 — Activate the environment and run the parser

**Activate** the test automation venv (required once per shell session):
```bash
source <path-to-test-venv>/bin/activate
```

**Run** from the `test_suite/` directory (sibling of `CODE_REPO/`):
```bash
cd <workspace>/test_suite
python3 ../CODE_REPO/skills/regtest-keyword-test-to-scenario/scripts/keyword_test_to_context.py <TEST_NAME_OR_PATH>
```

`<TEST_NAME_OR_PATH>` accepts:
- Partial test name: `TESTGROUP_A_TCASE_01`
- Full test name: `TESTGROUP_A_TCASE_01_example`
- Relative path: `componentTests/PRODUCT_COMPONENT/test_cases/TESTGROUP_A/TESTGROUP_A_TCASE_01_example.robot`
- Absolute path

The script automatically searches under `componentTests/PRODUCT_COMPONENT/test_cases/` if the
file is not found directly.

**Capture to a temp file:**
```bash
python3 ../CODE_REPO/skills/regtest-keyword-test-to-scenario/scripts/keyword_test_to_context.py \
    <TEST_NAME> > /tmp/ctx.json
```

Read `/tmp/ctx.json` — this is your context for Step 2.

---

## Step 2 — Understand the JSON context

```jsonc
{
  "test_name": "TESTGROUP_A_TCASE_01_example",
  "file_path": "test_suite/componentTests/PRODUCT_COMPONENT/test_cases/TESTGROUP_A/...",
  "output_path": "/workspace/test_suite/componentTests/PRODUCT_COMPONENT/test_cases/TESTGROUP_A/TESTGROUP_A_TCASE_01_example.md",
  "category": "TESTGROUP_A",
  "settings": {
    "doc": "file-level documentation (author, brief description)",
    "setup_keyword": "general_setup",
    "setup_args": ["PRODUCT_CFG=${PRODUCT_CFG}"],
    "teardown_keyword": "general_teardown",
    "resources": ["proj_name_02.robot"]
  },
  "key_variables": { "...": "..." },
  "test_case": {
    "name": "...",
    "doc": "TRACE-ID:[24610746#0]",
    "proj_name_03": "24610746#0",
    "tags": ["TESTGROUP_A", "${PRODUCT_VERSION}", "SCRIPT_STATE_RELEASED"],
    "steps": [
      {"keyword": "ProjType78 valid", "args": ["@{clients}"]},
      {"keyword": "...", "args": ["..."]}
    ]
  },
  "used_keywords": { "...": {} },
  "mock_libraries": { "proj_name_25.so": "example platform mock" },
  "participants": [ { "alias": "US", "decl": "participant ..." } ],
  "resources_loaded": ["..."]
}
```

Each test and keyword step has a `map` object resolved from
`reference/keyword_map.yaml`:

| `map` content | Meaning |
|---------------|---------|
| `summary`, `puml`, `groups`, `clients_from`, `positional_args`, `named_args`, `review_args` | Matching rule: use `summary` as "What it does"; resolve the fragment using the supplied args and capture groups |
| `ignore: true` | Test bookkeeping — do not draw |
| `wrapper: true`, `frame`, `wrapped_step` | Wrapper keyword: render the wrapped step's mapping inside the frame |
| `unmapped: true` | No rule — read the keyword body in `used_keywords` and describe only what it really does |

**Key fields:**

| Field | Use |
|-------|-----|
| `settings.doc` | File-level description → test objective |
| `test_case.doc` + `test_case.proj_name_03` | Test objective, requirements-tool link |
| `test_case.tags` | Category badge, PRODUCT version, lifecycle state |
| `key_variables["${PRODUCT_CFG}"]` | PRODUCT config → pre-conditions |
| `key_variables["@{clients}"]` | Active clients → sequence diagram participants |
| `key_variables["${ld_preload}"]` | Mock `.so` files injected (platform mocks) |
| `settings.setup_args` | Mock predefine file → initial platform state |
| `test_case.steps` | Ordered test steps → sequence diagram and steps table |
| `used_keywords[<name>].doc` | Plain-English keyword description → "What it does" column |
| `used_keywords[<name>].steps` | Sub-steps → sequence diagram arrows |
| `step.map` | Deterministic keyword → PlantUML rule from `keyword_map.yaml` |
| `mock_libraries` | Description of each LD_PRELOAD mock → pre-conditions |
| `participants` | Fixed participant declarations/order for the diagram |
| `key_variables["projMember47*"]` | Module versions before/after → expected result |

---

## Step 3 — Build the diagram from the references

`keyword_map.yaml` supplies the keyword descriptions, matching PlantUML fragments, participant
order, mock-library descriptions, and placeholder syntax. `usecase_puml_reference.md` is a
style example for hand-written fragments; use its `hide footbox`, `box`, `group`, and `create`
conventions where they fit the test flow.

Use `step.map.puml` when mapped, resolving `{aN}` from `positional_args`, `{kw:name}` from
`named_args`, and `{gN}` from `groups`. Use `clients_from` when present; otherwise expand `{client}`
for the clients in `@{clients}`. `{env:key}` is not populated by the parser: use a value only if
it is established by the test context; otherwise keep the map's fallback or omit the detail.
Honor `review_args` by checking the keyword body for behavior changes, skip `ignore` steps,
and render `wrapped_step` inside its wrapper `frame`.
For `unmapped` steps, use the keyword body and its ordered sub-steps; do not invent interactions.
Expand `@call` and `@predefines` as described in the YAML header. Declare only used participants,
preserving the order in `participants`. Use `mock_libraries` for the mock pre-condition; when
it is empty, check setup arguments and resource keywords before concluding there are no mocks.

---

## Step 4 — Generate the Markdown document

Use this exact template:

```markdown
# <TEST_NAME>

> **Category:** `<category>` | **TRACE-ID:** `<proj_name_03>` | **PRODUCT Version:** `<from tags>` | **Status:** `<SCRIPT_STATE_* from tags>`

---

## Test Objective

<one or two plain-English paragraphs from settings.doc + test_case.doc>

---

## Pre-conditions

### System Configuration
- **PRODUCT config:** `<${PRODUCT_CFG}>` — <describe: signature checking, client count, etc.>
- **PRODUCT clients:** `<@{clients}>` — <N> client(s) active
- **Mock libraries:** <list .so names from ${ld_preload} with what each simulates>
- **Startup mock:** `<filename from setup_args>` — <initial platform state>
- **Module(s) under test:** `<client1.mod1>` — current version `<from projMember47>`, target `<from <target-version-keyword>>`

### Initial State
- PRODUCT not running; started fresh by `general_setup`
- No active session
- Platform state as defined by the startup mock

### Test Tags
`<tag1>` `<tag2>` `<tag3>`

---

## Sequence Diagram

```plantuml
@startuml
title <TEST_NAME>
hide footbox
' participants + fragments from keyword_map.yaml (Step 3)
...
@enduml
` ``

> Paste into [planttext.com](https://planttext.com) to render.

---

## Test Steps

| # | Keyword | Arguments | What it does |
|---|---------|-----------|--------------|
| 1 | `ProjType78 valid` | client1 | ... |

---

## Expected Result

<plain-English paragraphs describing what the test asserts>
```
