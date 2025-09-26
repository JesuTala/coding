# llm_feedback_critic.py — Claude-only critic
import openai
import time
import traceback
from typing import Optional, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_community.callbacks.manager import get_openai_callback
import json, re, random

openai.api_base = 'http://localhost:5436/v1'
openai.api_key = ''  # dummy
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'
headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com'
}
VERTEX_ORG = "d6190288-07ae-445b-91e6-2cfd6894fd0c"

_CRITIC_SYS_PROMPT = """You are a strict, helpful code-evaluation critic.
Given: (1) the code file, (2) the task description, and (3) the latest evaluator's JSON result,
decide if that result is satisfactory. If not satisfactory, provide one concise piece of feedback that would likely fix the issue in the next attempt.

Return ONLY one JSON object with keys:
- verdict: "SATISFACTORY" | "NOT_GOOD_ENOUGH"
- feedback: string (empty if satisfactory)

Rules:
- Be concrete and brief.
- Do not ask for more data; suggest how to fix classification/reasoning/format.
"""

_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)

def _extract_json(text: str) -> Dict[str, Any]:
    text = (text or "").strip()
    # plain json
    try:
        return json.loads(text)
    except Exception:
        pass
    # fenced
    m = _JSON_RE.search(text)
    if m:
        return json.loads(m.group(1))
    # balanced
    in_str, esc, depth, start = False, False, 0, -1
    for i, ch in enumerate(text):
        if ch == '"' and not esc:
            in_str = not in_str
        if not in_str:
            if ch == '{':
                if depth == 0: start = i
                depth += 1
            elif ch == '}':
                if depth > 0:
                    depth -= 1
                    if depth == 0 and start != -1:
                        return json.loads(text[start:i+1])
        esc = (ch == '\\' and not esc)
    raise ValueError("Critic could not parse JSON.")

class LLMFeedbackCritic:
    def __init__(self, model: str, temperature: float | None = None):
        self.model = model
        self.temperature = temperature

    def judge(self, *, system_prompt_for_eval: str, code: str, evaluator_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Returns dict: {"verdict": "SATISFACTORY"|"NOT_GOOD_ENOUGH", "feedback": "<string>"}
        """
        chat = ChatOpenAI(
            model=self.model,
            base_url=openai.api_base,
            api_key="dummy",
            organization=VERTEX_ORG,
            default_headers=headers,
            temperature=self.temperature if self.temperature is not None else 0.0,
            top_p=1.0,
            max_tokens=1000,
        )

        task = (
            "Task description (evaluator's system prompt):\n"
            f"{system_prompt_for_eval}\n\n"
            "Code file:\n"
            f"{code}\n\n"
            "Evaluator latest JSON result:\n"
            f"{json.dumps(evaluator_json, ensure_ascii=False)}\n\n"
            "Return ONLY JSON with keys: verdict, feedback."
        )

        messages = [
            SystemMessage(content=_CRITIC_SYS_PROMPT),
            HumanMessage(content=task),
        ]

        with get_openai_callback() as cb:
            resp = chat.invoke(messages)
            raw = (getattr(resp, "content", "") or "").strip()
            try:
                parsed = _extract_json(raw)
            except Exception:
                # fallback conservative
                parsed = {"verdict": "NOT_GOOD_ENOUGH", "feedback": "Ensure the JSON uses required keys and category set; fix any formatting or missing fields."}

        verdict = (parsed.get("verdict") or "").strip().upper()
        feedback = (parsed.get("feedback") or "").strip()
        if verdict not in ("SATISFACTORY", "NOT_GOOD_ENOUGH"):
            verdict = "NOT_GOOD_ENOUGH"
        if verdict == "SATISFACTORY":
            feedback = ""

        return {"verdict": verdict, "feedback": feedback}
