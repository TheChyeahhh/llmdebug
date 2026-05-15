# llmdebug

> Diagnose why your LLM tool failed. Root cause classification for AI pipelines — not just error messages.

Research shows **42% of apparent "hallucinations" are actually pipeline failures** — token limits, bad prompts, retrieval misses — not model problems. llmdebug tells you which one you're dealing with and exactly how to fix it.

---

## What it does

Takes any LLM failure — a traceback, a bad response, or both — and classifies the true root cause from a precise taxonomy, then gives you concrete fix steps.

No more guessing whether your AI tool is broken because of a bad prompt, a token limit, a rate limit, or an actual model hallucination.

---

## Root cause taxonomy

| Cause | What it means |
| --- | --- |
| `PROMPT_ISSUE` | Vague instructions, missing constraints, no output format specified |
| `TOKEN_LIMIT` | Response was truncated — hit max_tokens and cut off |
| `CONTEXT_SATURATION` | Context window near limit, degraded reasoning or inconsistency |
| `JSON_FORMAT_FAILURE` | Model returned malformed JSON when structured output was required |
| `RATE_LIMIT` | 429 / quota exceeded — too many requests |
| `API_ERROR` | HTTP 5xx, connection timeout, network failure |
| `HALLUCINATION` | Model stated false information confidently |
| `RETRIEVAL_MISS` | RAG/search returned irrelevant, empty, or wrong chunks |
| `MODEL_DEGRADATION` | Responses getting shorter, vaguer, or lower quality |

---

## Demo

```bash
$ llmdebug error.log
```

```text
──────────────────────────────── llmdebug ────────────────────────────────────
  Heuristic hint: TOKEN_LIMIT
  Error text:     1,243 chars
  Backend:        claude

╭─────────────────────────── Failure Diagnosis ───────────────────────────────╮
│                                                                             │
│  ## Root Cause                                                              │
│  TOKEN_LIMIT — The model hit max_tokens=512 and the response was cut off   │
│  mid-sentence, causing a JSON parse failure downstream.                    │
│                                                                             │
│  ## Confidence                                                              │
│  HIGH — The traceback shows JSONDecodeError at position 2048, matching     │
│  the exact token limit set in the API call.                                │
│                                                                             │
│  ## Why This Failed                                                         │
│  The prompt requests a structured JSON response but max_tokens was set     │
│  too low. The model started writing valid JSON but was hard-stopped before │
│  closing braces, producing malformed output that failed to parse.          │
│                                                                             │
│  ## Fix Steps                                                               │
│  1. Increase max_tokens to at least 1024 for JSON responses                │
│  2. Add a closing instruction: "Ensure all JSON brackets are closed"       │
│  3. Add retry logic that detects truncation and retries with higher limit  │
│                                                                             │
│  ## Prevention                                                              │
│  Always set max_tokens relative to your expected output size, not a        │
│  generic default. For JSON outputs, validate before using and retry.       │
│                                                                             │
╰─────────────────────────────────────────────────────────────────────────────╯
```

---

## Installation

**Mac / Linux:**

```bash
git clone https://github.com/TheChyeahhh/llmdebug.git
cd llmdebug
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

**Windows:**

```bash
git clone https://github.com/TheChyeahhh/llmdebug.git
cd llmdebug
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

---

## Setup

```bash
cp .env.example .env
```

```env
ANTHROPIC_API_KEY=sk-ant-your-key-here
OPENAI_API_KEY=sk-your-key-here
AI_BACKEND=claude
```

---

## Usage

```bash
# Analyze an error log or traceback file
llmdebug error.log

# Pipe output from a failing tool
python my_llm_tool.py 2>&1 | llmdebug

# Analyze just a bad response
llmdebug --response "the model output that was wrong or incomplete"

# Full context — error + original prompt + bad response
llmdebug error.log --prompt "your system prompt here" --response "bad output"

# Interactive paste mode
llmdebug

# Use OpenAI instead of Claude
llmdebug error.log --backend openai
```

---

## How it works

1. **Heuristic pre-scan** — regex patterns instantly flag obvious causes (429 errors, JSON decode errors, "context length exceeded", etc.)
2. **AI deep analysis** — Claude or GPT-4o analyzes the full context using the heuristic hint + the complete failure taxonomy
3. **Structured diagnosis** — returns root cause, confidence level, mechanism explanation, fix steps, and prevention strategy

---

## Why not just use Langfuse or LangSmith?

Langfuse is a full observability platform — great for production monitoring, requires setup, accounts, and infrastructure. **llmdebug is a diagnostic CLI** — drop it into any project, paste a failure, get an answer. No setup, no account, no dashboards.

---

## Requirements

- Python 3.9+
- A [Claude API key](https://console.anthropic.com) or [OpenAI API key](https://platform.openai.com)

---

## Future Ideas

- `--watch` mode to monitor a log file and auto-diagnose new failures
- JSON output for integration into CI/CD pipelines
- Pattern database — track recurring failure types across projects
- GitHub Actions integration

---

## License

MIT
