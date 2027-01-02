"""Compiles the question-path `StateGraph` (`docs/spec/decisions/graph.md`, ADR 0009):

    load_memory -> input_guardrail -> router -> (retrieve_context + generate_answer
                                                  | needs_more_context_response
                                                  | task_not_supported_response)
                -> output_guardrail -> save_memory

Two Phase-2 scoping simplifications, both flagged in the PR description:

- `router`'s `task` branch has nowhere to go yet (the `agent` node is Phase 3), so it
  routes to a fixed "not supported yet" response instead.
- An `output_guardrail` rejection goes straight to a fixed Clarification Request — no
  retry loop yet (Phase 4 scope per `docs/ROADMAP.md`).

Wiring (which `ModelClient`/`DecisionEngine`/`Retriever` backs the graph) happens here,
at the edge, per the `clean-architecture` skill — callers (tests, and later the API/queue
wiring in Tasks 2-3) pass in whichever real or fake ports they want.
"""

from __future__ import annotations

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from marginalia.core.models import DecisionEngine, ModelClient
from marginalia.graph import nodes
from marginalia.graph.state import GraphState
from marginalia.rag.search import Retriever
from marginalia.router.router import RouterIntent


def build_graph(
    *,
    decision_engine: DecisionEngine,
    generator: ModelClient,
    retriever: Retriever,
    checkpointer: BaseCheckpointSaver[str] | None = None,
) -> CompiledStateGraph[GraphState, None, GraphState, GraphState]:
    workflow = StateGraph(GraphState)

    workflow.add_node("load_memory", nodes.build_load_memory_node())
    workflow.add_node("input_guardrail", nodes.build_input_guardrail_node(decision_engine))
    workflow.add_node("router", nodes.build_router_node(decision_engine))
    workflow.add_node("retrieve_context", nodes.build_retrieve_context_node(retriever))
    workflow.add_node("generate_answer", nodes.build_generate_answer_node(generator))
    workflow.add_node("needs_more_context_response", nodes.build_needs_more_context_node())
    workflow.add_node("task_not_supported_response", nodes.build_task_not_supported_node())
    workflow.add_node("output_guardrail", nodes.build_output_guardrail_node(decision_engine))
    workflow.add_node("save_memory", nodes.build_save_memory_node())

    workflow.add_edge(START, "load_memory")
    workflow.add_edge("load_memory", "input_guardrail")
    workflow.add_conditional_edges(
        "input_guardrail",
        nodes.route_after_input_guardrail,
        {"blocked": "save_memory", "allowed": "router"},
    )
    workflow.add_conditional_edges(
        "router",
        nodes.route_after_router,
        {
            RouterIntent.QUESTION.value: "retrieve_context",
            RouterIntent.TASK.value: "task_not_supported_response",
            RouterIntent.NEEDS_MORE_CONTEXT.value: "needs_more_context_response",
        },
    )
    workflow.add_edge("retrieve_context", "generate_answer")
    workflow.add_edge("generate_answer", "output_guardrail")
    workflow.add_edge("needs_more_context_response", "output_guardrail")
    workflow.add_edge("task_not_supported_response", "output_guardrail")
    workflow.add_edge("output_guardrail", "save_memory")
    workflow.add_edge("save_memory", END)

    return workflow.compile(checkpointer=checkpointer)
