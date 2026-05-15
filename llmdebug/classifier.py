from __future__ import annotations

import re

# ── Root cause taxonomy ────────────────────────────────────────────────────────

CAUSES = {
    "PROMPT_ISSUE":        "Instructions unclear, missing constraints, conflicting directives, no output format specified",
    "TOKEN_LIMIT":         "Output truncated — response hit max_tokens and was cut off",
    "CONTEXT_SATURATION":  "Context window near limit causing degraded reasoning or inconsistency",
    "JSON_FORMAT_FAILURE": "Model returned malformed or invalid JSON when structured output was required",
    "RATE_LIMIT":          "429 / quota exceeded — too many requests to the API",
    "API_ERROR":           "HTTP 5xx, connection timeout, or network-level failure",
    "HALLUCINATION":       "Model stated false information confidently — made up names, dates, citations, or facts",
    "RETRIEVAL_MISS":      "RAG / search returned irrelevant, empty, or wrong chunks",
    "MODEL_DEGRADATION":   "Responses getting shorter, vaguer, or lower quality than expected",
}

# ── Fast heuristic pre-scanner ─────────────────────────────────────────────────
# Returns a best-guess cause before the AI runs, to enrich the prompt.

HEURISTIC_PATTERNS: list[tuple[str, str]] = [
    (r"429|rate.?limit|quota.?exceed|too.?many.?request", "RATE_LIMIT"),
    (r"context.?length.?exceed|maximum.?context|max.?tokens|token.?limit|truncat", "TOKEN_LIMIT"),
    (r"connection.?refused|connection.?timeout|timed.?out|network.?error|ssl.?error|500|502|503|504", "API_ERROR"),
    (r"json.?decode|json.?parse|invalid.?json|expecting.?value|unterminated.?string|jsondecodeerror", "JSON_FORMAT_FAILURE"),
    (r"hallucin|made.?up|fabricat|doesn.?t.?exist|not.?real|invented", "HALLUCINATION"),
    (r"no.?results|empty.?retriev|retrieval.?fail|no.?chunks|not.?found.?in.?knowledge", "RETRIEVAL_MISS"),
]


def heuristic_scan(text: str) -> str | None:
    lower = text.lower()
    for pattern, cause in HEURISTIC_PATTERNS:
        if re.search(pattern, lower):
            return cause
    return None


# ── AI prompt builder ──────────────────────────────────────────────────────────

def build_prompt(
    error: str | None,
    prompt_text: str | None,
    response: str | None,
    heuristic_hint: str | None,
) -> str:
    taxonomy = "\n".join(
        f"- {cause}: {desc}" for cause, desc in CAUSES.items()
    )

    sections: list[str] = []
    if error:
        sections.append(f"Error / traceback:\n```\n{error[:4000]}\n```")
    if prompt_text:
        sections.append(f"Prompt that was used:\n```\n{prompt_text[:2000]}\n```")
    if response:
        sections.append(f"Model response (potentially bad):\n```\n{response[:3000]}\n```")

    hint_line = (
        f"\nHeuristic pre-scan suggests: {heuristic_hint} (confirm or override this)\n"
        if heuristic_hint else ""
    )

    return f"""You are a senior LLM systems engineer who specializes in diagnosing failures in AI-powered applications.

Research shows that 42% of apparent "hallucinations" are actually pipeline failures — token limits, bad prompts, retrieval misses — not model problems. Your job is to identify the TRUE root cause.

Analyze the following LLM tool failure and respond in this EXACT format:

## Root Cause
[CATEGORY] — one-sentence diagnosis (category must be one of the taxonomy below)

## Confidence
HIGH / MEDIUM / LOW — one-line reason for your confidence level

## Why This Failed
2-4 sentences explaining the specific failure mechanism. Be precise — reference specific error messages, line numbers, or response patterns where visible.

## Fix Steps
Numbered list of concrete steps. Include actual code snippets or config changes where relevant.

## Prevention
1-2 sentences on how to architect against this class of failure in future.

Root cause taxonomy:
{taxonomy}
{hint_line}
---
{chr(10).join(sections)}"""
