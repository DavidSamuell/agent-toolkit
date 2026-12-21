---
name: deep-research
description: Conduct deep, multi-agent research on complex topics by spawning parallel subagents that independently search, analyze, and synthesize information. Use for broad surveys, multi-angle investigations, or exhaustive comparisons. Do not use for simple factual lookups.
license: Apache-2.0
---

<!--
Adapted from google-gemini/demolab skills/deep-research (Apache-2.0, upstream commit
6a5e364; see LICENSE in this directory). Changes: Gemini-specific subagent names and
the artifact directory replaced with a per-harness mapping for Claude Code, OMP and
Codex. December 2026: the workflow adds a single-context default, a "unique facts first"
return format, a grounding check before synthesis and optional cheaper workers, based on
arXiv 2612.24280, arXiv 2612.28759, Perplexity's "Collaboration beats routing" and
Dan Holloran's note on citation APIs.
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

1. Orient first: clarify scope only if genuinely ambiguous. If the topic is unfamiliar, run one quick search to map the landscape. Default to researching in your own context: on strong models one well-run agent matches a team at a fraction of the cost. Fan out only when the question splits into tracks that are truly independent and need breadth (different sources, periods or regions), not to go deeper on one thread. Then decompose into 2 to 3 non-overlapping sub-questions on strong or high-thinking models, and at most 5 otherwise. For narrow or single-fact lookups, answer directly.
2. Gather in parallel: spawn concurrent research subagents (see above). If subagent tools are unavailable, execute the search tracks directly. Give each subagent a distinct angle, time frame, source scope, and a budget of at most 8 to 12 web searches or tool steps. Where the harness lets you pick a model per subagent, workers may run on a cheaper model while you, the stronger model, lead and check; never hand the lead or the synthesis to the cheaper model.
3. Keep evidence primary: tell subagents to verify claims against primary sources rather than search snippets, include exact quotes or raw outputs for key numbers, and return partial verified findings plus remaining gaps when they hit their search budget instead of looping. Ask each subagent to open its report with the facts it thinks the other tracks probably lack, each with its source, before the facts any search would find. When you weigh a claim, count how many independent sources back it, not how many subagents repeated it: several workers citing one origin are one source.
4. Resolve gaps and avoid straggler stalls: read findings as they arrive. If most subagents finish and one track stalls, cancel the stalled worker and move on. Run one targeted follow-up pass only if important gaps remain, and spawn a fresh verification subagent only for high-stakes or data-heavy reports.
5. Check grounding before you write: for each key claim, number or quote in the draft, confirm that the quoted passage from its source actually says it, not only that a citation is attached. Drop a claim its passage does not support, or move it to the Unresolved section with the reason, and mark any claim that has no source as uncited.
6. Synthesize: reply in chat by default. If the user asks for a file or the report runs longer than about a page, write it to a Markdown file in the working directory and keep the chat reply to a short pointer and key decisions. Use Simplified Technical English, inline clickable citations, a 2-sentence top-line summary, and a brief Unresolved section whenever sources conflict or data is missing.
