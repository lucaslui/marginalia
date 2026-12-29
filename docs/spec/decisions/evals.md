# Implementation Decisions — Evals

Part of [the spec](../../SPEC.md).

Three golden datasets: RAG (question, expected Paper, reference answer), agent
(message, expected intent/Action/outcome), judge calibration
(human-labeled Review or answer quality). Recall@k/MRR for RAG; intent/Action/outcome
match plus judge verdict for the agent; TPR/TNR/confusion matrix for calibration.
