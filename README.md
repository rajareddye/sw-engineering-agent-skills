# SW Engineering Agent Skills

A VS Code extension that contributes agent skills (`contributes.chatSkills`) from `skills/`.

Source: [github.com/rajareddye/sw-engineering-agent-skills](https://github.com/rajareddye/sw-engineering-agent-skills)

| Skill | Purpose |
|---|---|
| `onboarding` | Guided onboarding to a codebase |
| `ground-and-explain` | Source-grounded explanations with cited symbols |
| `concept-implementation` | Turn a concept into an implementation plan across repositories |
| `product-architecture-guide` | Generate an architecture learning guide and machine-checkable rules |
| `product-code-review` | Review C++14 changes against a maintained rulebook |
| `coverage-delta-gaps` | Discover delta coverage gaps from a Git diff and a coverage XML report |
| `regtest-keyword-test-to-scenario` | Turn a keyword-driven test file into a Markdown scenario with PlantUML |
| `setup-git-repos` | Clone repositories and create a branch for a ticket |

## Placeholders

The skills use neutral placeholders. Define your own values for them in your environment:

| Placeholder | Meaning |
|---|---|
| `PRODUCT`, `PRODUCT_LONG_NAME` | Product name |
| `CODE_REPO`, `PAL_REPO`, `TEST_REPO`, `EMULATOR_REPO`, ... | Repository names |
| `GIT_HOST`, `GIT_HTTPS_BASE_URL`, `CI_SERVER_URL`, `ARTIFACT_REGISTRY_URL` | Hosts and base URLs |
| `TICKET-0001` | Ticket ID example |
| `VARIANT_A` ... | Release lines / variants |
| `TESTGROUP_A` ... | Test groups |
| `ProjTypeNN`, `projMemberNN`, `proj_name_NN` | Example code identifiers (class, member, file) |

The published extension is intentionally generic. Configure project-specific values only in a private
workspace or fork; do not commit them to the extension.

## Requirements

- Python 3 with PyYAML (`check_architecture.py`, `parse_delta_gaps.py`)
- A keyword-driven test framework Python package (`keyword_test_to_context.py`)
- `git` and the `gh` CLI (`setup-git-repos`)
