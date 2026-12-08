---
name: ground-and-explain
description: 'Explain or reconstruct a class using only what exists in this codebase — search before filling any gap.'
argument-hint: Class or symbol to explain
disable-model-invocation: true
---

Target: the currently selected code, or the class/symbol named in my message if nothing is selected.

Before writing anything, search this workspace for every type and method the
target references — go find them, don't recall them from general knowledge.
Then follow these rules, in order:

1. For each referenced symbol (class, method, member), search the codebase
   for its actual definition. If you find it, cite the file and use its real
   signature and body — never invent behavior for something that already
   exists here.
2. If a method is declared but you can't find a body anywhere in this
   workspace (header without a matching .cpp, or similar), say so explicitly,
   then fill it in — but only after checking how sibling methods in the
   same class handle locking, error handling, and logging, and matching
   that exact pattern. Cite the file/method you copied the pattern from.
3. If a symbol isn't in this codebase at all (external dependency, generated
   code, something in a submodule you can't see), say that plainly. Only
   then propose a minimal stand-in, clearly labeled as invented, not found.
4. Never write "this is standard" or "typically this would be" as a
   substitute for checking. If you didn't check, say you didn't.
5. Name the exact operation/API at each step, not just its effect. State
   complexity or cost concretely (O(n), lock held, allocation) rather than
   "efficient." If there's a simpler alternative, name it and say exactly
   what breaks with it.

Finish with a ledger, split into exactly these three groups:
- **Found in this codebase** — symbol → file path (and line, if you have it)
- **Filled in, pattern-matched** — symbol → which existing file/method the
  pattern was copied from
- **Not in this codebase** — symbol → why it's out of reach (external dep,
  not indexed, generated, etc.), and that the stand-in is invented

If nothing in the codebase resolves an ambiguity — two equally plausible
ways to fill a gap — say that too, instead of picking one silently.