# product-architecture-guide

Generates two source-grounded artifacts from `CODE_REPO` and `PAL_REPO`:

| Output | Purpose | Location |
|---|---|---|
| Architecture learning guide (Markdown, inline PlantUML) | Explains layering, the async infrastructure, ownership and how to extend the design | Workspace root, default `PRODUCT_ARCHITECTURE_LEARNING_GUIDE.md` |
| `architecture_rules.yaml` | Machine-checkable `ARCH-PRODUCT-xxx` facts (include boundaries, CMake link and include scopes) | `skills/product-code-review/rules/architecture_rules.yaml` |

`SKILL.md` is the instruction set Copilot follows. This README is the operating guide.

## When to use it

- Onboarding, or you need the "why" behind the PRODUCT/PAL layering.
- The architecture changed: new target, moved dependency, new platform, new async abstraction.
- `check_architecture.py` fails after a legitimate code change, or reports baseline drift.
- Do not use it to record review lessons. Those go into `product-code-review/rules/rulebook.yaml`.

## How to use it

Run from the workspace root, so that `CODE_REPO` and `PAL_REPO` are visible:

```text
/product-architecture-guide
```

Optional: pass a guide file name, for example `/product-architecture-guide MY_GUIDE.md`. An existing guide and rules file are updated in place, and rule IDs stay stable.

## Check the rules without Copilot

```bash
python3 skills/product-architecture-guide/scripts/check_architecture.py [rulesFile] [--update-baseline]
```

Needs Python 3 and PyYAML. Exit 0 means:

- the file is well formed (required fields, enums, no duplicate IDs);
- every `active` rule passes;
- every `violated` rule fails exactly at its `known_violations`.

It also prints baseline drift when either repository is newer than the commits recorded in the rules file. Use `--update-baseline` only after the rules were re-verified. Suitable as a CI step.

## Rule file basics

- `status`: `active` (must hold), `violated` (known debt, listed in `known_violations`), `deprecated`, `superseded`.
- `check.method`: `include-grep` (regex over globbed files, passes on no match), `cmake-target` (exact `public`/`private`/`interface` lists), `manual` (needs `examples`).
- When a known violation is fixed, the checker asks you to promote the rule to `active`.
- Do not hand-edit statuses to make the checker pass; fix the code or regenerate the rules.

## Diagram style

All sequence diagrams follow [reference/usecase_puml_reference.md](reference/usecase_puml_reference.md): layer boxes, real `Class::method(args)` messages, explicit returns and `throw`, and the thread hand-over. Edit that file to change the house style.

## Files

- [SKILL.md](SKILL.md): the skill instructions.
- [scripts/check_architecture.py](scripts/check_architecture.py): validator and runner.
- [reference/usecase_puml_reference.md](reference/usecase_puml_reference.md): the PlantUML style reference.

See also [../product-code-review/README.md](../product-code-review/README.md) for how the review skill consumes these outputs.
