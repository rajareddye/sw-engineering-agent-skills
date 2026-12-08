# regtest-keyword-test-to-scenario

Generate a  self-contained Markdown scenario document — with inline
PlantUML sequence diagrams — from any keyword-driven test framework `.robot` test file in the
`PRODUCT_COMPONENT` component test suite.

The document answers a single question: **"What functionality is this test verifying?"**
It is aimed at developers unfamiliar with the specific test case who need to quickly
understand its objective, pre-conditions, execution flow, and expected result.

---

## Invoking via Copilot Chat (recommended)

### Option A — `/regtest-keyword-test-to-scenario` slash command

1. Open the Chat panel (`Ctrl+Alt+I`).
2. Type `/regtest-keyword-test-to-scenario` and press **Tab** or **Enter**.
3. Provide the test name or `.robot` file path when prompted.
4. Copilot runs the parser, reads the structured context, and writes the scenario document.

> **Tip:** You can pass the test name inline, e.g.
> `/regtest-keyword-test-to-scenario TESTGROUP_A_TCASE_01`

### Option B — Plain-language skill trigger

Describe what you need in the Chat panel — the `regtest-keyword-test-to-scenario` skill
triggers automatically:

```
what does TESTGROUP_A_TCASE_01 test?
```
```
generate a scenario doc for TESTGROUP_C_TCASE_03_example.robot
```
```
explain this test: TESTGROUP_B_TCASE_12_example
```

---

## Prerequisites

- Keyword-driven test framework 7.x Python package (provides the AST API used by the parser script)
- PyYAML (loads `reference/keyword_map.yaml`; missing/invalid map only emits a warning)
- Test automation venv must be activated before running:

```bash
source <path-to-test-venv>/bin/activate
```

---

## CLI Usage

Run from the `test_suite/` directory (sibling of `CODE_REPO/`):

```bash
cd <workspace>/test_suite

python3 ../CODE_REPO/skills/regtest-keyword-test-to-scenario/scripts/keyword_test_to_context.py \
    <TEST_NAME_OR_PATH> > /tmp/ctx.json
```

`<TEST_NAME_OR_PATH>` accepts:

| Format | Example |
|--------|---------|
| Partial test name | `TESTGROUP_A_TCASE_01` |
| Full test name | `TESTGROUP_A_TCASE_01_example` |
| Relative path | `componentTests/PRODUCT_COMPONENT/test_cases/TESTGROUP_A/TESTGROUP_A_TCASE_01_example.robot` |
| Absolute path | `/path/to/tests/TESTGROUP_A_TCASE_01_example.robot` |

The script searches automatically under `componentTests/PRODUCT_COMPONENT/test_cases/` when
the file is not found directly.

---

## Output

The scenario document is written beside the input `.robot` file:

```
<input test file directory>/<TEST_NAME>.md
```

The parser JSON includes this resolved absolute path as `output_path`.

The document contains:

| Section | Content |
|---------|---------|
| **Test Objective** | Plain-English summary derived from file-level and test-level doc strings |
| **Pre-conditions** | PRODUCT config, active clients, mock libraries, initial platform state, module versions |
| **Sequence Diagram** | PlantUML `@startuml` diagram showing all test actors and message flow |
| **Test Steps** | Table of keywords with arguments and a plain-English "What it does" description |
| **Expected Result** | What the test asserts and why the behaviour is correct |

---

## Reference files

| File | Role |
|------|------|
| `reference/keyword_map.yaml` | Deterministic Test keyword → PlantUML rules; `keyword_test_to_context.py` annotates every step with its matching rule (`map`) and lists LD_PRELOAD mock descriptions |
| `reference/usecase_puml_reference.md` | Style reference for PlantUML diagrams (layer boxes, retry groups, thread creation) |
