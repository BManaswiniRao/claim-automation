"""Draft the long parts of the activity report (Highlights, Key Takeaways, Summary)
from the team's rough notes, using Claude.

Needs an Anthropic API key, saved as ANTHROPIC_API_KEY in the app's Secrets
(Streamlit Cloud) or in .streamlit/secrets.toml / an environment variable (this laptop).
Costs a few cents per report.
"""
import os

import anthropic
from pydantic import BaseModel

MODEL = "claude-opus-5-5"

SYSTEM = """You write the 'Synopsis of the Activity' for official activity reports of the \
School of Business and Management, CHRIST (Deemed to be University), Bangalore.

House style (follow it exactly):
- Formal, third person, past tense, Indian/British English spelling (e.g. "organised", "emphasised").
- Highlights of the Activity: 8 to 12 short points in the order things happened, each one or \
two full sentences. Name people with their titles and roles exactly as given in the notes.
- Key Takeaways: 6 to 10 points, each one sentence, about what participants learned or what \
the event showed. Start most with phrases like "The event emphasised...", \
"Students were encouraged to...", "The importance of ... was highlighted.".
- Summary of the Activity: one paragraph of 120 to 200 words covering what, when, where, \
who spoke and why it mattered.
- No bullet symbols, numbers or headings inside the points; the report adds its own.

Use only facts from the event details and notes. Never invent names, numbers, quotes, \
results or prizes. If the notes are thin, write fewer, more general points rather than \
making things up."""


class Synopsis(BaseModel):
    highlights: list[str]
    takeaways: list[str]
    summary: str


class DraftError(Exception):
    """A problem the team can understand and fix."""


def find_api_key(secrets=None):
    try:
        if secrets is not None and "ANTHROPIC_API_KEY" in secrets:
            return secrets["ANTHROPIC_API_KEY"]
    except Exception:          # no secrets file at all
        pass
    return os.environ.get("ANTHROPIC_API_KEY")


def draft_synopsis(details: str, notes: str, api_key: str, client=None) -> Synopsis:
    """details: event facts already typed in the form. notes: the team's rough notes."""
    if not api_key:
        raise DraftError("The AI helper is not switched on yet: no API key has been saved. "
                         "You can still type the Highlights, Key Takeaways and Summary yourself.")
    if not notes.strip():
        raise DraftError("Please type some notes about what happened at the event first.")

    client = client or anthropic.Anthropic(api_key=api_key, timeout=180.0)
    try:
        response = client.beta.messages.parse(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium"},
            system=SYSTEM,
            messages=[{"role": "user", "content":
                       f"Event details:\n{details}\n\nNotes from the team:\n{notes}"}],
            output_format=Synopsis,
        )
    except anthropic.AuthenticationError:
        raise DraftError("The saved API key was not accepted. Please check it in the app's Secrets.")
    except anthropic.PermissionDeniedError:
        raise DraftError("The API key is not allowed to use this model. Please check the Anthropic account.")
    except anthropic.RateLimitError:
        raise DraftError("The AI helper is busy or the account has run out of credit. "
                         "Please try again in a minute, or check the credit balance.")
    except anthropic.APIStatusError as exc:
        raise DraftError(f"The AI helper had a problem ({exc.status_code}). Please try again.")
    except anthropic.APIConnectionError:
        raise DraftError("Could not reach the AI helper. Please check the internet connection.")

    if response.stop_reason == "refusal":
        raise DraftError("The AI helper declined to write this. Please type these parts yourself.")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise DraftError("The AI helper's answer was incomplete. Please try again.")
    return response.parsed_output
