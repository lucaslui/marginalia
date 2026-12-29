# Terms of use — uploaded content and copyright

Marginalia is a personal/educational open-source project (see root `README.md`), not a
commercial product. This document is a product/engineering policy, not legal advice —
read it as "what the system assumes and enforces," not as a substitute for your own
judgment about what you're allowed to upload.

## Who is responsible for what you upload

**The Researcher who uploads a Paper is solely responsible for having the right to
process it.** By confirming the upload checkbox, the Researcher is asserting that at
least one of the following is true:

- the Paper is published under an open license (e.g. Creative Commons, arXiv's default
  distribution terms) that permits this kind of personal processing; or
- their use falls under a fair use / fair dealing exception for personal research and
  study in their jurisdiction; or
- they otherwise hold the rights or authorization needed to process this specific
  document (e.g. they are an author of the paper).

Marginalia does not verify legal ownership and cannot make that judgment on the
Researcher's behalf — it only runs the Copyright Guardrail described below as a
best-effort signal, never as a substitute for the Researcher's own confirmation.

## What the system does and does not do with uploaded content

- Only extracted text and vector embeddings derived from a Paper are stored, for
  retrieval within that Researcher's own Knowledge Base.
- The original PDF and derived text are not redistributed, shared with other
  Researchers, or used for anything beyond serving that Researcher's own queries.
- A Researcher can delete a Paper (or an entire Knowledge Base) at any time; deletion
  removes the stored text and embeddings.

## The Copyright Guardrail

At ingestion time, before a Paper is chunked and embedded, a guardrail inspects the PDF
for signals that it may come from a paywalled or otherwise closed source (publisher DRM
metadata, a copyright notice inconsistent with an open-access claim, watermarks typical
of subscription downloads). When such a signal is found, ingestion pauses and asks the
Researcher to explicitly re-confirm before proceeding — it never blocks silently, and it
never decides the legal question itself; it only makes the Researcher's attention
explicit at the moment it matters most.

## Takedown

Since content lives only inside each Researcher's own Knowledge Base and is never
redistributed, there is no public surface to request a takedown from. A Researcher
removes their own content by deleting the Paper or Knowledge Base, at any time, from the
product itself.
