# memory

Phase 2 stub. `memory.py`'s `MemoryContext`, `load_memory` and `save_memory` match the
shape `docs/spec/decisions/graph.md`'s node sequence expects (`load_memory` at the start
of a Conversation, `save_memory` at the end), but don't read or write anything real yet —
Semantic, Episodic and Procedural Memory (`docs/GLOSSARY.md`) are Phase 4 scope
(`docs/ROADMAP.md`). `graph` calls these two functions directly; this module imports
nothing from `graph` (root `CLAUDE.md`'s module-dependency rule).

No `researcher_id` anywhere here: v1 is single-Researcher-per-deployment
(`docs/spec/out-of-scope.md`), so memory is scoped to a Knowledge Base alone, not a
Researcher+Knowledge Base pair.
