"""Claude explains the score and drafts both messages. It does NOT score.

The score is passed *into* the prompt as a given fact; the prompt explicitly
forbids the model from assigning one. That is the "LLM explains, it doesn't
decide" split, made concrete.
"""
from __future__ import annotations

import json
import logging

from . import config
from .models import CompanyIntel, Score

log = logging.getLogger("warmpath")


class ClaudeError(RuntimeError):
    pass


PROMPT_TEMPLATE = """You are a customer-success intelligence assistant. A champion (a customer's
internal advocate) has changed jobs. Given the structured event below, return
ONLY a JSON object with these fields, no preamble:

{{
  "churn_alert": {{
    "account": "<Company A>",
    "why_it_matters": "<2 sentences: lost advocate, renewal risk>",
    "recommended_action": "<one concrete step>",
    "draft_message": "<short internal note to the CS owner of A>"
  }},
  "expansion_opportunity": {{
    "company": "<Company B>",
    "why_warm": "<1 sentence: champion already loves us>",
    "context": "<1 sentence from the web-search signal>",
    "recommended_action": "<one concrete step>",
    "draft_message": "<short, warm outreach to the champion at their new role>"
  }}
}}

Cite only facts present in the event. Do not invent. Do NOT assign a score —
the score is provided to you. Keep messages human and brief, no hype.

EVENT:
{event}
"""


def _build_event_text(
    champion: str, old: str, new: str, intel: CompanyIntel, score: Score
) -> str:
    return "\n".join(
        [
            f"champion_name: {champion}",
            f"old_company_A: {old}",
            f"new_company_B: {new}",
            f"B_headcount: {intel.headcount}",
            f"B_industry: {intel.industry}",
            f"B_funding: {intel.funding_stage}",
            f"ICP_fit_score (given): {score.value}/100 ({score.bucket})",
            f"hiring_flag (given): {intel.is_hiring} ({len(intel.open_roles)} open roles)",
            f"web_context_fact: {intel.web_fact or 'none available'}",
        ]
    )


MAX_TOKENS = 2048
CLAUDE_RETRIES = 2  # total attempts before giving up


def explain_and_draft(
    champion: str, old: str, new: str, intel: CompanyIntel, score: Score
) -> dict:
    """In mock mode, returns the deterministic templated draft (expected — that's
    the zero-key fixture path). In live mode, calls Claude; on repeated failure it
    RAISES rather than silently substituting the template — a live run should show
    an honest failure for that champion.
    """
    if config.MOCK_MODE:
        insight = _mock_response(champion, old, new, intel, score)
        insight["source"] = "mock"
        return insight

    event = _build_event_text(champion, old, new, intel, score)
    from anthropic import Anthropic

    client = Anthropic(api_key=config.ANTHROPIC_API_KEY)
    last_exc: Exception | None = None
    for attempt in range(1, CLAUDE_RETRIES + 1):
        try:
            resp = client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=MAX_TOKENS,
                thinking={"type": "disabled"},  # short JSON draft — no reasoning needed
                output_config={"effort": "low"},
                messages=[{"role": "user", "content": PROMPT_TEMPLATE.format(event=event)}],
            )
            insight = _parse_json(_extract_text(resp))
            insight["source"] = "claude"
            return insight
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            log.warning("Claude call attempt %d/%d failed: %s", attempt, CLAUDE_RETRIES, exc)

    raise ClaudeError(f"Claude explain/draft failed after {CLAUDE_RETRIES} attempts: {last_exc}")


def _extract_text(resp) -> str:
    """Join all text blocks. With extended thinking enabled, resp.content also
    contains ThinkingBlocks (no .text) before the text block, so we can't assume
    content[0] is the answer."""
    parts = [
        block.text
        for block in resp.content
        if getattr(block, "type", None) == "text" and hasattr(block, "text")
    ]
    if not parts:
        raise ClaudeError("Claude response contained no text block")
    return "\n".join(parts)


def _parse_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ClaudeError(f"No JSON object in Claude response: {text[:200]}")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ClaudeError(f"Malformed JSON from Claude: {exc}") from exc


def _mock_response(
    champion: str, old: str, new: str, intel: CompanyIntel, score: Score
) -> dict:
    first_name = champion.split()[0] if champion else "there"
    context = intel.web_fact or f"{new} is active in the {intel.industry or 'sector'} space."
    return {
        "churn_alert": {
            "account": old,
            "why_it_matters": (
                f"{champion}, our internal advocate at {old}, has left the company. "
                "With the champion gone, the upcoming renewal is exposed and adoption may stall."
            ),
            "recommended_action": (
                f"Have the CS owner for {old} identify a new internal sponsor "
                "before the next renewal checkpoint."
            ),
            "draft_message": (
                f"Heads up — {champion} has left {old}. They were our main champion there, "
                "so I'd flag the renewal as at-risk and line up a new sponsor this week."
            ),
        },
        "expansion_opportunity": {
            "company": new,
            "why_warm": (
                f"{champion} already knows and trusts us from {old} and now leads at {new}."
            ),
            "context": context,
            "recommended_action": (
                f"Send {champion} a warm congratulations note and offer to help "
                f"stand us up at {new}."
            ),
            "draft_message": (
                f"Hi {first_name}, congrats on the move to {new}! Loved working with you at {old}. "
                "If it's ever useful to bring what we did together into your new team, "
                "I'd be glad to help."
            ),
        },
    }