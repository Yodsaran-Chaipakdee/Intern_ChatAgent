# Project Secretary Concept

The system acts as a project secretary, not only a chat summarizer.

It should do three jobs:

1. Summarize what happened.
2. Maintain a persistent wiki so knowledge compounds over time.
3. Track actions, risks, decisions, blockers, owners, and evidence.

## Layers

- Raw sources: immutable LINE exports, meeting notes, files.
- Normalized data: JSONL records with timestamps and evidence ids.
- Wiki: markdown pages maintained by the agent.
- Reports: daily, weekly, monthly, and cross-group summaries for PM/executives.

## Why not only RAG?

RAG re-discovers knowledge at query time. This system compiles knowledge into a persistent project wiki. Every ingest updates topics, groups, timeline, risks, actions, and decisions.
