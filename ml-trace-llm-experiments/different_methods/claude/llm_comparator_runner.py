# llm_comparator_runner.py — Claude-only
import openai
import time
import traceback
from concurrent.futures import as_completed, ThreadPoolExecutor
from typing import Optional, Dict, Any, List
import sys
sys.path.append('/home/mtala/mtala_nfs/ml-trace-llm-experiments')

from experiment_utils import EvaluationStandalone  # para validar forma
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd
from pydantic import ValidationError
import json
import re
import random

# ---------------------------------------------------------------------
# Muttley / RPC (Claude)
# ---------------------------------------------------------------------
openai.api_base = 'http://localhost:5436/v1'
openai.api_key = ''  # dummy
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'
headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com'
}
VERTEX_ORG = "d6190288-07ae-445b-91e6-2cfd6894fd0c"

def _invoke_with_backoff(chat, messages, max_retries=6, base_delay=0.6, cap=20.0):
    delay = base_delay
    for attempt in range(1, max_retries + 1):
        try:
            return chat.invoke(messages)  # success
        except openai.RateLimitError as e:
            if attempt == max_retries:
                raise
            # jittered exponential backoff
            sleep_for = delay + random.uniform(0, 0.5)
            time.sleep(min(cap, sleep_for))
            delay = min(cap, delay * 1.8)
        except Exception as e:
            # Non-429; rethrow (or handle separately if you want)
            raise

# ---- Helpers (mismos que en llm_runner) --------------------------------
def _sanitize_quotes(text: str) -> str:
    if not text: return text
    return (text
            .replace('“', '"').replace('”', '"')
            .replace("’", "'").replace("`", "`"))

def _extract_json_fence(text: str) -> str | None:
    if not text: return None
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else None

def _extract_first_balanced_object(text: str) -> str | None:
    if not text: return None
    in_str = False
    esc = False
    depth = 0
    start = -1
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
                        return text[start:i+1]
        esc = (ch == '\\' and not esc)
    return None

def _kv_lines_to_payload(text: str) -> Dict[str, Any] | None:
    if not text: return None
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    payload: Dict[str, Any] = {}
    cur_key = None
    for ln in lines:
        m = re.match(r'^("?([A-Za-z _]+)"?)\s*:\s*(.*)$', ln)
        if m:
            key = m.group(2).strip()
            val = m.group(3).strip().rstrip(',')
            cur_key = key
            payload[cur_key] = val.strip('"')
        elif cur_key in ("Reason",):
            payload[cur_key] = (payload.get(cur_key, "") + " " + ln).strip()
    return payload if payload else None

def _coerce_payload(payload: Dict[str, Any], file_path: str) -> Dict[str, Any]:
    keymap = {
        "File": "file_path",
        "File Path": "file_path",
        "file": "file_path",
        "Decision": "evaluation",
        "Evaluation": "evaluation",
        "Category": "category",
        "Reason": "reason",
        "Score": "score",
    }
    norm: Dict[str, Any] = {}
    for k, v in payload.items():
        kk = keymap.get(k, k)
        kk = kk if not isinstance(kk, str) else kk.strip().lower().replace(" ", "_")
        norm[kk] = v
    if not norm.get("file_path"):
        norm["file_path"] = file_path
    if isinstance(norm.get("reason"), str):
        norm["reason"] = norm["reason"].replace("\n", " ").replace("\r", " ").strip()
    if isinstance(norm.get("score"), str):
        m = re.search(r"\d+", norm["score"])
        if m:
            try:
                norm["score"] = int(m.group())
            except Exception:
                pass
    return norm

def _parse_to_eval_payload(raw: str, file_path: str) -> Dict[str, Any]:
    raw = _sanitize_quotes(raw or "").strip()
    if not raw:
        raise ValueError("Empty Claude response content")

    try:
        payload = json.loads(raw)
        if isinstance(payload, dict):
            return _coerce_payload(payload, file_path)
    except Exception:
        pass

    block = _extract_json_fence(raw)
    if block:
        try:
            return _coerce_payload(json.loads(block), file_path)
        except Exception:
            pass

    block = _extract_first_balanced_object(raw)
    if block:
        try:
            return _coerce_payload(json.loads(block), file_path)
        except Exception:
            pass

    kv = _kv_lines_to_payload(raw)
    if kv:
        return _coerce_payload(kv, file_path)

    pairs = {}
    for key in ["Evaluation", "Decision", "Category", "Reason", "Score", "File Path", "File", "file_path"]:
        m = re.search(fr'{key}\s*:\s*"(.*?)"', raw, re.IGNORECASE | re.DOTALL)
        if m:
            pairs[key] = m.group(1)
    if pairs:
        return _coerce_payload(pairs, file_path)

    raise ValueError("Could not parse Claude output into payload")

# ---------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------
class ProcessingResult:
    def __init__(self):
        self.evaluation: Optional[Dict[str, Any] | str] = None
        self.error: Optional[str] = None
        self.latency: Optional[float] = None
        self.prompt_tokens: Optional[int] = None
        self.completion_tokens: Optional[int] = None

    def set_evaluation(self, evaluation):
        self.evaluation = evaluation
        return self

    def set_error(self, error: str):
        self.error = error
        return self

    def set_latency(self, latency: float):
        self.latency = latency
        return self

    def set_prompt_tokens(self, prompt_tokens: int):
        self.prompt_tokens = prompt_tokens
        return self

    def set_completion_tokens(self, completion_tokens: int):
        self.completion_tokens = completion_tokens
        return self

    def __repr__(self):
        return f"ProcessingResult(evaluation={self.evaluation}, error={self.error}, latency={self.latency})"

# ---------------------------------------------------------------------
# Comparator CLAUDE-ONLY
# ---------------------------------------------------------------------
class LLMComparatorEvaluator:
    def __init__(self, model: str, system_prompt: str, structured_output: bool,
                 times: int = 1, temperature: float = None,
                 max_workers: int = None, comparison_df: pd.DataFrame = None):
        self.max_workers = max_workers
        self.model = model
        self.temperature = temperature
        self.system_prompt = system_prompt
        self.times = times
        self.comparison_df = comparison_df

    def process_item(self, identifier: str) -> ProcessingResult:
        result = ProcessingResult()
        try:
            start_time = time.time()
            total_prompt_tokens = 0
            total_completion_tokens = 0
            votes: List[Dict[str, Any]] = []

            matched_row = self.comparison_df[self.comparison_df["file_path"] == identifier]
            if matched_row.empty:
                raise ValueError(f"No comparison entry found for {identifier}")
            row = matched_row.iloc[0]

            comparison_str = f"""
file_path: {row['file_path']}

LLM 1:
- evaluation: {row['evaluation_1']}
- category: {row['category_1']}
- reason: {row['reason_1']}
- score: {row['score_1']}

LLM 2:
- evaluation: {row['evaluation_2']}
- category: {row['category_2']}
- reason: {row['reason_2']}
- score: {row['score_2']}
""".strip()

            chat = ChatOpenAI(
                model=self.model,
                base_url=openai.api_base,
                api_key="dummy",
                organization=VERTEX_ORG,
                default_headers=headers,
                temperature=self.temperature if self.temperature is not None else 0.0,
                top_p=1.0,
                max_tokens=5000,
            )

            for _ in range(self.times):
                random_token = random.randint(1000, 9999)
                instruction = (
                    "Compare the two evaluations and select the most accurate according to the rules.\n"
                    "Return ONLY one JSON object with keys: file_path, evaluation, category, reason, score.\n"
                    "Do not include any prose before or after the JSON.\n"
                    f"RandomToken:{random_token}\n\n"
                )
                messages = [
                    SystemMessage(content=self.system_prompt),
                    HumanMessage(content=instruction + comparison_str),
                ]

                with get_openai_callback() as cb:
                    response = _invoke_with_backoff(chat,messages)
                    raw = (getattr(response, "content", None) or "").strip()
                    payload = _parse_to_eval_payload(raw, identifier)
                    payload['file_path'] = identifier

                    print(f"\n🟨 Claude RAW output [COMPARATOR {identifier}] (model={self.model}):\n{raw[:1000]}\n")
                    try:
                        EvaluationStandalone(**payload)
                    except ValidationError:
                        pass

                    votes.append(payload)
                    total_prompt_tokens += cb.prompt_tokens
                    total_completion_tokens += cb.completion_tokens

            final_eval = votes[0]
            result.set_evaluation(final_eval)  # dict
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)

        except Exception:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, file_paths: List[str]) -> Dict[str, ProcessingResult]:
        results = {}
        print("LLM Comparator Runner Claude-only")
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_id = {executor.submit(self.process_item, path): path for path in file_paths}
            for future in as_completed(future_to_id):
                identifier = future_to_id[future]
                try:
                    results[identifier] = future.result()
                except Exception:
                    results[identifier] = ProcessingResult().set_error(traceback.format_exc())
        return results
