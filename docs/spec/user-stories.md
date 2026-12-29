# User Stories

Part of [the spec](../SPEC.md). Vocabulary: see [GLOSSARY.md](../GLOSSARY.md).

## Researcher — building a Knowledge Base

1. As a Researcher, I want to create a Knowledge Base for a research area, so that
   retrieval never mixes papers from unrelated topics.
2. As a Researcher, I want to upload one or more PDFs into a Knowledge Base, so that the
   Assistant can answer questions grounded in them.
3. As a Researcher, I want to confirm, per upload, that I have the right to process this
   PDF (open license, fair use, or my own authorization), so that the responsibility for
   that judgment is explicit and mine, not an assumption the system makes silently.
4. As a Researcher, I want ingestion to extract title/authors/year/venue automatically,
   so that I don't have to hand-type metadata for every paper.
5. As a Researcher, I want to see ingestion progress and be told if a PDF failed to
   parse, so that I know my Knowledge Base is actually complete.
6. As a Researcher, I want to delete a Paper or an entire Knowledge Base, with an
   explicit confirmation step, so that I don't lose material by an accidental click.

## Researcher — using the Assistant

7. As a Researcher, I want to ask a question and get an answer grounded only in my
   Knowledge Base, with the specific Papers cited, so that I can trust it isn't
   fabricating a citation.
8. As a Researcher, I want to see the response streaming token by token, so the chat
   feels responsive on long answers.
9. As a Researcher, I want to see what the Assistant is currently doing (searching the
   Knowledge Base, drafting a Review), so I understand why a request is taking a while.
10. As a Researcher, I want to ask for a Literature Review of my Knowledge Base (or a
    subset of it) and receive a structured, citation-backed document, so I can use it as
    a draft for a related-work section.
11. As a Researcher, I want to confirm before the Assistant starts generating a
    Literature Review, since it is a slower/costlier action, so I don't trigger it by
    accident.
12. As a Researcher, I want to ask for Suggestions of next research steps based on gaps
    across my Papers, so I get a starting point for what to investigate next.
13. As a Researcher, I want the Assistant to ask me for more Papers or more context
    instead of guessing, when my Knowledge Base doesn't cover my question.
14. As a Researcher, I want the Assistant to remember my stated preferences (citation
    style, level of detail, tone) across Conversations, so I don't repeat them every
    time.
15. As a Researcher, I want the Assistant to remember the outcome of past Conversations
    about this Knowledge Base, so follow-up questions have continuity.
16. As a Researcher, I want my Conversation to keep working if my connection drops
    mid-stream, so I don't lose a long answer.

## Maintainer of this repository (portfolio reader)

17. As a reader, I want a root README with the graph diagram, infrastructure diagram, how
    to run it, and an index in teaching order, so I can understand the system in one
    pass.
18. As a reader, I want the glossary and ADRs linked, so I understand *why* each decision
    was made, not just what the code does.
19. As a reader, I want tests and CI to pass without needing any paid API key, so I can
    verify correctness without spending money.
20. As a reader, I want an example env file, so I know exactly what to configure to run
    it myself.
