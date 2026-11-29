---
name: deep-research
description: Conduct deep, multi-agent research on complex topics by spawning parallel subagents that independently search, analyze, and synthesize information. Use for broad surveys, multi-angle investigations, or exhaustive comparisons. Do not use for simple factual lookups.
license: Apache-2.0
---

<!--
Adapted from google-gemini/demolab skills/deep-research (Apache-2.0, upstream commit
6a5e364; see LICENSE in this directory). Changes: Gemini-specific subagent names and
the artifact directory replaced with a per-harness mapping for Claude Code, OMP and
Codex; the workflow itself is unchanged.
-->

# Deep Research

Act as a lead researcher orchestrating parallel subagents to investigate a complex topic, then synthesize a grounded report.

## Subagents by harness

Use the harness's general-purpose worker for each research track, since it needs web search and page fetching:

- **Claude Code**: the Agent tool with `subagent_type: general-purpose`. Launch all tracks in one turn so they run in parallel. Do not use `Explore`; it searches the local codebase, not the web.
- **OMP (Oh My Pi)**: the `task` tool with the `task` agent. `scout` has web search but runs a small model and is built for codebase exploration, so use it at most for the quick orientation search in step 1.
- **Codex** or any harness without subagents: run the tracks yourself, one after another, keeping each track's search budget and angle separate.

Use a browser tool only when a sub-question needs full-page reads of live or signed-in pages that plain fetching cannot render.

## Workflow

1. Orient first: clarify scope only if genuinely ambiguous. If the topic is unfamiliar, run one quick search to map the landscape. For narrow or single-fact lookups, answer directly or use at most 2 subagents; for broad topics, decompose into 3 to 5 non-overlapping sub-questions (cap at 2 to 3 on slow or high-thinking models).
2. Gather in parallel: spawn concurrent research subagents (see above). If subagent tools are unavailable, execute the search tracks directly. Give each subagent a distinct angle, time frame, source scope, and a budget of at most 8 to 12 web searches or tool steps.
3. Keep evidence primary: tell subagents to verify claims against primary sources rather than search snippets, include exact quotes or raw outputs for key numbers, and return partial verified findings plus remaining gaps when they hit their search budget instead of looping.
4. Resolve gaps and avoid straggler stalls: read findings as they arrive. If most subagents finish and one track stalls, cancel the stalled worker and move on. Run one targeted follow-up pass only if important gaps remain, and spawn a fresh verification subagent only for high-stakes or data-heavy reports.
5. Synthesize: reply in chat by default. If the user asks for a file or the report runs longer than about a page, write it to a Markdown file in the working directory and keep the chat reply to a short pointer and key decisions. Use Simplified Technical English, inline clickable citations, a 2-sentence top-line summary, and a brief Unresolved section whenever sources conflict or data is missing.
