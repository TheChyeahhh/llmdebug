from __future__ import annotations

import os
import sys
import click
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.rule import Rule
from dotenv import load_dotenv

from .classifier import heuristic_scan, build_prompt, CAUSES
from .ai import diagnose

load_dotenv()
console = Console()

CONFIDENCE_COLORS = {"HIGH": "red", "MEDIUM": "yellow", "LOW": "dim"}


@click.command()
@click.argument("errorfile", required=False, type=click.Path(exists=True, readable=True))
@click.option("--prompt", "-p", "prompt_text", default=None,
              help="The LLM prompt that caused the failure.")
@click.option("--response", "-r", default=None,
              help="The bad model response to analyze.")
@click.option("--backend", "-b", default=None,
              type=click.Choice(["claude", "openai"], case_sensitive=False),
              help="AI backend. Defaults to AI_BACKEND env var or claude.")
def main(
    errorfile: str | None,
    prompt_text: str | None,
    response: str | None,
    backend: str | None,
) -> None:
    """Diagnose why your LLM tool failed — root cause, not just symptoms.

    \b
    Three ways to use llmdebug:

      1. Analyze an error file or log:
         llmdebug error.log
         cat traceback.txt | llmdebug

      2. Analyze a bad model response:
         llmdebug --response "the model output that was wrong"

      3. Full context — prompt + response + error:
         llmdebug error.log --prompt "your prompt" --response "bad output"

    \b
    Root causes detected:
      PROMPT_ISSUE       TOKEN_LIMIT        CONTEXT_SATURATION
      JSON_FORMAT_FAILURE  RATE_LIMIT       API_ERROR
      HALLUCINATION      RETRIEVAL_MISS     MODEL_DEGRADATION
    """
    selected_backend = backend or os.getenv("AI_BACKEND", "claude").lower()

    # Collect error text
    error_text: str | None = None

    if errorfile:
        error_text = Path(errorfile).read_text(encoding="utf-8", errors="replace")[:6000]
    elif not sys.stdin.isatty():
        error_text = sys.stdin.read().strip()[:6000]

    # Need at least one input
    if not any([error_text, prompt_text, response]):
        console.print()
        console.print(Panel(
            "[bold]Paste your error, traceback, or bad response below.[/bold]\n\n"
            "Press [bold cyan]Ctrl+D[/bold cyan] (Mac/Linux) or "
            "[bold cyan]Ctrl+Z + Enter[/bold cyan] (Windows) when done.",
            border_style="dim", padding=(1, 2),
        ))
        console.print()
        lines = []
        try:
            while True:
                lines.append(input())
        except EOFError:
            pass
        error_text = "\n".join(lines).strip()[:6000]

    if not any([error_text, prompt_text, response]):
        console.print("[bold red]Error:[/bold red] No input provided.")
        sys.exit(1)

    # Fast heuristic scan on all available text
    all_text = " ".join(filter(None, [error_text, prompt_text, response]))
    hint = heuristic_scan(all_text)

    console.print()
    console.print(Rule("[dim]llmdebug[/dim]"))
    if hint:
        console.print(f"  [dim]Heuristic hint:[/dim] {hint}")
    if error_text:
        console.print(f"  [dim]Error text:[/dim]    {len(error_text):,} chars")
    if prompt_text:
        console.print(f"  [dim]Prompt:[/dim]        {len(prompt_text):,} chars")
    if response:
        console.print(f"  [dim]Response:[/dim]      {len(response):,} chars")
    console.print(f"  [dim]Backend:[/dim]       {selected_backend}")
    console.print()

    prompt = build_prompt(error_text, prompt_text, response, hint)

    with console.status("[bold green]Diagnosing failure...[/bold green]"):
        try:
            result = diagnose(prompt, selected_backend)
        except ValueError as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            sys.exit(1)
        except Exception as e:
            console.print(f"[bold red]Unexpected error:[/bold red] {e}")
            sys.exit(1)

    # Extract confidence for color
    border = "cyan"
    for conf, color in CONFIDENCE_COLORS.items():
        if conf in result.upper()[:200]:
            border = color
            break

    console.print(
        Panel(
            Markdown(result),
            title="[bold cyan]Failure Diagnosis[/bold cyan]",
            border_style=border,
            padding=(1, 2),
        )
    )
    console.print()


if __name__ == "__main__":
    main()
