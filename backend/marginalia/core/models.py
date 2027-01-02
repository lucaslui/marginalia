"""The model factory (`docs/spec/decisions/models.md`, ADR 0002, ADR 0008, ADR 0009):
one `ModelClient` port with a swappable adapter per model role, plus the Decision
Engine — a narrower, structured-output-only use of the generator role that answers the
typed yes/no or multiple-choice questions guardrails, the router and (Phase 3's)
confirmation gate need, never writing Researcher-facing prose itself.

This is cross-cutting infrastructure (alongside `core.settings`, `core.db`) rather than
part of any single domain concept — `router`, `guardrails`, `ingestion` and `graph` all
depend on it, so it lives in `core` per root `CLAUDE.md`'s one exception to "organize by
domain concept." Per the `clean-architecture` skill: domain logic in those modules talks
only to the `ModelClient`/`DecisionEngine` ports below, never to the `anthropic`/`groq`
SDKs directly — those are imported only inside the two adapter classes here.

Only two of the three roles are implemented: generator (`AnthropicModelClient`) and
worker (`GroqModelClient`). The judge role (higher-capability, eval-scoring only) isn't
built until Phase 5 — see `docs/ROADMAP.md`.
"""

from __future__ import annotations

import json
from typing import Literal, Protocol, TypeVar

from pydantic import BaseModel

from marginalia.core.settings import get_settings

T = TypeVar("T", bound=BaseModel)

Effort = Literal["low", "medium", "high"]


class ModelClientError(RuntimeError):
    """A model call failed or returned no usable output (empty text, a schema the
    response didn't satisfy, a non-`end_turn` stop reason for structured output)."""


class ModelClientUnavailable(RuntimeError):
    """A role's provider credentials aren't configured. Raised by `generator()`/
    `worker()`, not by the adapters themselves — a caller that must never fail outright
    (e.g. `ingestion.metadata`'s best-effort extraction) checks settings itself and
    never calls the resolver in the first place, matching user story 19 (CI passes with
    no paid API key)."""


class ModelClient(Protocol):
    """Port for a chat-completion model call, with or without a Pydantic schema
    constraining the output. One real implementation per role (`AnthropicModelClient`,
    `GroqModelClient`); tests substitute a fake implementing this same shape
    (`backend-testing` skill)."""

    def generate_text(self, *, system: str, user: str, effort: Effort = "medium") -> str:
        """Free-form, Researcher-facing (or worker-subtask) text."""
        ...

    def generate_structured(
        self, *, system: str, user: str, schema: type[T], effort: Effort = "medium"
    ) -> T:
        """A response validated against `schema`, used directly (Paper metadata
        extraction) or via the `DecisionEngine` wrapper below (routing, guardrails)."""
        ...


class DecisionEngine(Protocol):
    """Port for the Decision Engine (`docs/GLOSSARY.md`): a narrow, calibrated
    structured-output question over the generator role. Router and guardrail domain
    logic depend on this port, not on `ModelClient` directly, so a test can script exact
    verdicts per call without caring which model role backs them."""

    def decide(self, *, system: str, user: str, schema: type[T]) -> T: ...


class GeneratorDecisionEngine:
    """The real Decision Engine: structured-output calls over the generator role's
    `ModelClient`, always at low effort — routing/guardrail classification is
    latency-sensitive and narrow (yes/no, multiple-choice), unlike a full
    Researcher-facing answer."""

    def __init__(self, client: ModelClient) -> None:
        self._client = client

    def decide(self, *, system: str, user: str, schema: type[T]) -> T:
        return self._client.generate_structured(
            system=system, user=user, schema=schema, effort="low"
        )


class AnthropicModelClient:
    """Generator-role adapter (ADR 0008) over the Anthropic Messages API. The `anthropic`
    SDK is imported only here — no other module in this codebase imports it."""

    def __init__(self, *, api_key: str, model: str) -> None:
        from anthropic import Anthropic

        self._client = Anthropic(api_key=api_key)
        self._model = model

    def generate_text(self, *, system: str, user: str, effort: Effort = "medium") -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=system,
            output_config={"effort": effort},
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        if not text:
            raise ModelClientError(f"no text in response (stop_reason={response.stop_reason})")
        return text

    def generate_structured(
        self, *, system: str, user: str, schema: type[T], effort: Effort = "medium"
    ) -> T:
        response = self._client.messages.parse(
            model=self._model,
            max_tokens=4096,
            system=system,
            output_config={"effort": effort},
            output_format=schema,
            messages=[{"role": "user", "content": user}],
        )
        if response.stop_reason != "end_turn" or response.parsed_output is None:
            raise ModelClientError(
                f"no usable structured output (stop_reason={response.stop_reason})"
            )
        return response.parsed_output


class GroqModelClient:
    """Worker-role adapter (ADR 0002) over the Groq chat-completions API — mechanical
    subtasks (Paper metadata extraction today; Conversation summarization, Review
    section drafts later). The `groq` SDK is imported only here. Groq has no notion of
    `effort`/thinking depth, so that parameter is accepted (for `ModelClient` Protocol
    compatibility) but unused."""

    def __init__(self, *, api_key: str, model: str) -> None:
        from groq import Groq

        self._client = Groq(api_key=api_key)
        self._model = model

    def generate_text(self, *, system: str, user: str, effort: Effort = "medium") -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise ModelClientError("empty response from worker model")
        return content

    def generate_structured(
        self, *, system: str, user: str, schema: type[T], effort: Effort = "medium"
    ) -> T:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": schema.__name__, "schema": schema.model_json_schema()},
            },
        )
        content = response.choices[0].message.content
        if content is None:
            raise ModelClientError("empty structured-output response from worker model")
        return schema.model_validate(json.loads(content))


def generator() -> ModelClient:
    """Resolves the generator role (ADR 0008) from settings — swappable per environment
    variable without touching any code that calls it."""
    settings = get_settings()
    if not settings.anthropic_api_key:
        raise ModelClientUnavailable("ANTHROPIC_API_KEY not configured")
    return AnthropicModelClient(api_key=settings.anthropic_api_key, model=settings.generator_model)


def worker() -> ModelClient:
    """Resolves the worker role (ADR 0002) from settings."""
    settings = get_settings()
    if not settings.groq_api_key:
        raise ModelClientUnavailable("GROQ_API_KEY not configured")
    return GroqModelClient(api_key=settings.groq_api_key, model=settings.groq_worker_model)
