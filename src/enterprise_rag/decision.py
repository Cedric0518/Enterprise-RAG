"""One yes/no interface over three decision models: Gemini Decision 2, Nemotron 3.5 Decision, Jev.

Decision models answer typed questions about a shared input with probabilities instead of text.
All three accept the same kind of yes/no question, but each spells it a little differently. Here a
question is written once and translated for each model, so a comparison never depends on how the
question was worded for one of them.
"""

import asyncio
import os
import time
from dataclasses import dataclass

import httpx
from dotenv import load_dotenv

load_dotenv()

MODELS = ("gemini", "nemotron", "jev")
GEMINI_MODEL = os.environ.get("GEMINI_DECISION_MODEL", "gemini-decision-2")
NVIDIA_URL = os.environ.get("NVIDIA_DECISION_URL", "https://integrate.api.nvidia.com/v1/systemone")
NVIDIA_MODEL = os.environ.get("NVIDIA_DECISION_MODEL", "nvidia/nemotron-3.5-decision-8b")
JEV_MODEL = os.environ.get("JEV_MODEL", "jev-1.14.0")
MODEL_IDS = {"gemini": GEMINI_MODEL, "nemotron": NVIDIA_MODEL, "jev": JEV_MODEL}
PRICE_PER_MILLION = {"gemini": 0.10, "nemotron": 0.0, "jev": 0.042}  # input tokens; free endpoint


@dataclass(frozen=True)
class YesNo:
    """A yes/no question: what to decide, and what makes the answer yes or no."""

    instructions: str
    true: str
    false: str


@dataclass
class Decision:
    yes: dict[str, float]  # question name -> probability of yes
    input_tokens: int | None
    seconds: float


def _gemini(state: str, questions: dict[str, YesNo]) -> tuple[dict[str, float], int | None]:
    from google import genai

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"], http_options={"api_version": "v1beta"}
    )
    result = client.decisions.create(
        model=GEMINI_MODEL,
        input=state,
        questions={
            name: {
                "type": "noul",
                "instructions": q.instructions,
                "criteria": {"true_description": q.true, "false_description": q.false},
            }
            for name, q in questions.items()
        },
    )
    tokens = getattr(getattr(result, "usage", None), "total_input_tokens", None)
    return {name: float(result.answers[name].noul) for name in questions}, tokens


def _nemotron(state: str, questions: dict[str, YesNo]) -> tuple[dict[str, float], int | None]:
    body = {
        "model": NVIDIA_MODEL,
        "state": state,
        "questions": {
            name: {
                "type": "noul",
                "instructions": q.instructions,
                "criteria": {"true": q.true, "false": q.false},
            }
            for name, q in questions.items()
        },
    }
    headers = {"Authorization": f"Bearer {os.environ['NVIDIA_API_KEY']}"}
    response = httpx.post(NVIDIA_URL, headers=headers, json=body, timeout=60)
    response.raise_for_status()
    data = response.json()
    usage = data.get("usage") or {}
    tokens = usage.get("input_tokens", usage.get("prompt_tokens"))
    return {name: float(data["answers"][name]["noul"]) for name in questions}, tokens


def _jev(state: str, questions: dict[str, YesNo]) -> tuple[dict[str, float], int | None]:
    from typesafe_sdk import AsyncTypeSafeClient, Noul

    async def ask():
        client = AsyncTypeSafeClient(model=JEV_MODEL)
        typed = {
            name: Noul(instructions=q.instructions, criteria={"true": q.true, "false": q.false})
            for name, q in questions.items()
        }
        return await client.system_one(state=state, questions=typed)

    response = asyncio.run(ask())
    return {name: float(response.answers[name].noul) for name in questions}, None


CALLERS = {"gemini": _gemini, "nemotron": _nemotron, "jev": _jev}


def decide(model: str, state: str, questions: dict[str, YesNo], retries: int = 5) -> Decision:
    """Ask the questions about the state; wait and try again on a failure (rate limits)."""
    for attempt in range(retries):
        start = time.perf_counter()
        try:
            yes, tokens = CALLERS[model](state, questions)
            return Decision(yes, tokens, round(time.perf_counter() - start, 3))
        except Exception as error:
            if attempt == retries - 1:
                raise
            wait = 2**attempt
            print(f"  {model}: {error.__class__.__name__}: {str(error)[:120]}; retry in {wait}s")
            time.sleep(wait)
    raise AssertionError("unreachable")
