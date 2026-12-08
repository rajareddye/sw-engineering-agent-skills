---
name: onboarding
description: Produce a grounded "Thread Pool Design" onboarding document with PlantUML diagrams for the CODE_REPO thread pool, citing real code.
disable-model-invocation: true
---

Act as a senior C++ engineer producing onboarding documentation for CODE_REPO codebase's thread pool.
Search the workspace (do not guess) to find the thread pool implementation, its task queue, and every place tasks are submitted to it. Ground every claim in actual code: cite file paths and line numbers, and quote short (<10 line) excerpts where they clarify a point.

Produce a single Markdown document titled "Thread Pool Design" with these
sections:

1. Overview
   - What class/struct implements the pool, where it lives, and its
     public API (submission methods, construction/shutdown methods).
   - How many worker threads it creates and whether that's fixed,
     configurable, or based on hardware_concurrency().

2. Task representation
   - What a "task" actually is in this codebase (std::function, a custom
     Task/Job struct, a coroutine, etc.) and what state/capture it carries.
   - Whether tasks return values (std::future/promise) or are fire-and-forget.

3. Task queue and scheduling
   - The underlying container (queue, deque, priority_queue, lock-free
     ring buffer, etc.) and why that choice was made if evident from
     comments/history.
   - The scheduling policy: FIFO, priority-based, work-stealing per-thread
     queues, etc. Note if different worker threads can pick up tasks out
     of submission order.

4. Object ownership and lifetime
   - Who owns the queue, the worker threads, and individual task objects
     at each stage (submitted, queued, running, completed).
   - How ownership transfers from caller -> queue -> worker thread, and
     what happens to a task's resources after it runs (moved-from state,
     destruction, exceptions escaping the task, etc.).
   - Pool shutdown/destruction: how outstanding queued tasks and in-flight
     tasks are handled (drained vs discarded), and how worker threads are
     joined or detached.

5. Control flow (worked example)
   - Walk through one concrete task from `submit()`/`enqueue()` call site
     found in the repo, through queueing, pickup by a worker, execution,
     and completion/result delivery. Use real function and variable names
     from the code, not generic placeholders.

6. Thread synchronization
   - Every synchronization primitive involved (std::mutex, condition_variable,
     atomics, spinlocks, semaphores) with the exact member/variable name and
     what invariant it protects.
   - What is held under lock vs. run lock-free, and any lock-ordering rules
     if more than one mutex exists.
   - Any risk points you notice (e.g. task executed while holding the queue
     lock, missed wakeups, spurious wakeup handling, exception safety across
     the condition_variable wait).

7. Edge cases and gotchas
   - Empty/queue-full behavior, rejection policy, task deduplication (or
     lack of it), what happens on an exception thrown inside a task,
     and any TODOs/FIXMEs in the surrounding code worth flagging.

Include inline PlantUML diagrams (fenced ```plantuml blocks) for:

  a. A class/object diagram (`@startuml` ... `@enduml`) showing the pool,
     the queue, worker threads, and task objects with ownership
     (composition vs. aggregation vs. shared_ptr) arrows between them.

  b. A sequence diagram for the worked example in section 5, from the
     calling code's `submit()` invocation through to task completion,
     showing which thread (caller vs. worker) each step happens on.

  c. A state diagram for one worker thread's lifecycle (idle / waiting on
     condition_variable / running task / shutting down).

If the codebase's thread pool differs meaningfully from a textbook
implementation (e.g. work-stealing, thread-local queues, a lock-free
MPMC queue, coroutine-based tasks), call that out explicitly at the top
of the document rather than describing the generic pattern.