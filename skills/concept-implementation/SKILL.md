---
name: concept-implementation
description: concept_implementation
disable-model-invocation: true
---
**Skills to use:**
- `skills/product-code-review`
- `skills/ground-and-explain`
- `skills/regtest-keyword-test-to-scenario`

**References to study:**
- Epic: `epic_description.md`
- Task to-do: `task_ToDo.md`
- Code repository: `CODE_REPO`
- Test repository: `TEST_REPO`
- Requirements: `requirements`
- PlantUML template: `reference/usecase_puml_reference.md`

Also use everything learned in this session.

**Task:**
Study all of the skills and references above in depth before writing anything. Then create two Markdown documents at the root of the workspace. Both should include inline PlantUML diagrams.

**1. Functional concept**
- Give developer-level detail for each feature: components, interfaces, data flows, states, error handling and edge cases.
- Describe clear end-to-end use cases with actors, preconditions, main flow, alternative and error flows, and postconditions.
- Link each use case to its requirements, the epic and tasks, the code in `CODE_REPO`, `PAL_REPO` and the tests in `TEST_REPO`.
- Use component, sequence, activity and state diagrams where relevant.
- Write every use-case sequence diagram as inline PlantUML in the style of `reference/usecase_puml_reference.md`: `hide footbox`; participants grouped in `box` blocks per layer (Domain, Utilities, Platform Abstraction); `create` for spawned threads; `group` blocks for loops and retries; `void / throw Exception` on return arrows. Read the template before drawing.

**2. Implementation plan**
- Follow the existing detailed designs, and point out and justify any place where the plan departs from them.
- Show how it applies the SOLID principles and which design patterns it uses, and why.
- Cover concurrency, loops and threading: synchronization, race conditions, deadlocks, loop termination and resource cleanup.
- Include class and sequence diagrams where relevant; sequence diagrams follow the same template style.

**My architect asks a lot of probing questions, so both documents should answer them up front:**
- Base every statement on the references and cite the source file, code location or requirement ID. Keep verified facts separate from assumptions.
- Give the reason behind each design decision and the alternatives that were considered.
- State assumptions, constraints, risks, trade-offs and open questions openly.
- Include a table that links each requirement to its design, code and test.
- Include a section of likely architect questions with clear answers.