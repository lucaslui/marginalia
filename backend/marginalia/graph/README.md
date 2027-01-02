# graph

The question-path LangGraph `StateGraph` (`docs/spec/decisions/graph.md`, ADR 0009):
`state.py` defines `GraphState` (and `Citation`, the final response's structured
citation shape); `responses.py` holds fixed, non-generated Researcher-facing text for
the branches that don't call the generator (or that the output guardrail rejects);
`nodes.py` has one `build_*_node` factory per node, adapting `router`/`guardrails`/
`memory`'s plain domain logic (and `rag.search`'s `Retriever` port) into LangGraph node
callables; `build.py` wires the nodes and conditional edges into a compiled graph;
`run.py` is a thin `(knowledge_base_id, question, thread_id) -> AssistantReply` entry
point for later API/queue wiring.

Per root `CLAUDE.md`'s module-dependency rule, this is the one module allowed to import
from the others (`rag`, `memory`, `guardrails`, `router`, `core.models`) — none of them
import from `graph`. Wiring which `ModelClient`/`DecisionEngine`/`Retriever` backs a
compiled graph happens in `build_graph`'s caller (tests pass fakes; Tasks 2-3 pass real
adapters), per the `clean-architecture` skill.

Two Phase-2 scoping simplifications (see the PR description for the task that introduced
them):

- `router`'s `task` classification routes to a fixed "not supported yet" response — the
  `agent` node that would actually run an Action is Phase 3 scope.
- An `output_guardrail` rejection goes straight to a fixed Clarification Request, with no
  retry — the single-retry-then-Clarification-Request behavior is Phase 4 scope.

Tested via seam 1 (`docs/spec/testing.md`, `backend-testing` skill): the compiled graph
invoked with a fake `ModelClient`/`DecisionEngine`/`Retriever` and LangGraph's in-memory
checkpointer — no real model, Postgres or Qdrant needed (`tests/graph/`).
