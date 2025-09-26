# llm_runner.py  — Claude-only
import openai
import time
import traceback
from concurrent.futures import as_completed, ThreadPoolExecutor
from typing import Optional, Dict, Any
import sys
sys.path.append('/home/mtala/mtala_nfs/ml-trace-llm-experiments')

from experiment_utils import EvaluationStandalone, EvaluationWithComparison  # types solo para referencia de campos
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd
from pydantic import ValidationError
import json, re, random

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

# ---------------------------------------------------------------------
# Helpers de parsing (robustos para salida prose+JSON de Claude)
# ---------------------------------------------------------------------

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_ANON_FILEPATH_RE = re.compile(r'(["\']file_path["\']\s*:\s*["\'])ANONYMIZED_[^"\']*(["\'])', re.IGNORECASE)


def _extract_json_from_backticks(text: str) -> str | None:
    if not text:
        return None
    m = _JSON_BLOCK_RE.search(text)
    return m.group(1) if m else None

def _extract_balanced_json(text: str) -> str | None:
    if not text:
        return None
    in_str = False
    esc = False
    depth = 0
    start = -1
    for i, ch in enumerate(text):
        if ch == '"' and not esc:
            in_str = not in_str
        if not in_str:
            if ch == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif ch == '}':
                if depth > 0:
                    depth -= 1
                    if depth == 0 and start != -1:
                        return text[start:i+1]
        esc = (ch == '\\' and not esc)
    return None

def _parse_to_eval_payload(raw: str, identifier: str) -> dict:
    """
    Parse model raw text into the EvaluationStandalone payload dict,
    handling code fences, ints for score, null categories, and missing file_path.
    """
    if not raw:
        raise ValueError("Empty model response")

    # 1) Try plain JSON
    try:
        payload = json.loads(raw)
    except Exception:
        # 2) Try fenced JSON
        fenced = _extract_json_from_backticks(raw)
        if fenced:
            try:
                payload = json.loads(fenced)
            except Exception:
                payload = None
        else:
            payload = None

    # 3) Try balanced braces if still not parsed
    if payload is None:
        balanced = _extract_balanced_json(raw)
        if balanced:
            payload = json.loads(balanced)
        else:
            raise ValueError("Could not extract JSON from model output")

    # 4) Normalize fields
    # expected keys: evaluation, category, reason, score, file_path
    out = {
        "evaluation": str(payload.get("evaluation", "")),
        "category": payload.get("category", ""),
        "reason": str(payload.get("reason", "")),
        "score": payload.get("score", ""),
        "file_path": payload.get("file_path", ""),
    }

    # Normalize category
    if out["category"] in (None, "None", "null"):
        out["category"] = ""

    # Coerce score to string
    if out["score"] is None:
        out["score"] = ""
    else:
        out["score"] = str(out["score"])

    # Fix/restore file_path
    fp = (out["file_path"] or "").strip()
    if (not fp) or fp.startswith("ANONYMIZED_"):
        out["file_path"] = identifier  # authoritative

    return out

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
# Evaluador CLAUDE-ONLY
# ---------------------------------------------------------------------
class LLMEvaluator:
    """
    Procesa {file_path: code} en paralelo. Siempre usa Claude.
    """
    def __init__(self, model: str, system_prompt: str, structured_output: bool,
                 times: int = 1, temperature: float = None,
                 max_workers: int = None, second_llm_output: pd.DataFrame = None):
        self.max_workers = max_workers
        self.model = model
        self.temperature = temperature
        self.system_prompt = system_prompt
        self.times = times
        self.second_llm_output = second_llm_output

    def process_item(self, code: str, identifier: str, feedback: str="") -> ProcessingResult:
        result = ProcessingResult()
        try:
            start_time = time.time()
            total_prompt_tokens = 0
            total_completion_tokens = 0
            votes: list[Dict[str, Any]] = []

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
                fp_line = f"FILE_PATH::{identifier}"
                random_token = random.randint(1000, 9999)

                feedback_block = f"\n\nCRITIC_FEEDBACK:\n{feedback}\n" if feedback else ""

                if self.second_llm_output is not None:
                    matched_row = self.second_llm_output[self.second_llm_output["file_path"] == identifier]
                    if matched_row.empty:
                        previous_eval_str = "No previous evaluation available."
                    else:
                        row = matched_row.iloc[0]
                        previous_eval_str = (
                            f'''"file_path":"{row["file_path"]}","evaluation":"{row["evaluation"]}","category":"{row["category"]}","reason":"{row["reason"]}"'''
                        )
                    user_msg = (
                        f"{fp_line}\n"
                        f"Return ONLY one JSON object with keys: file_path, evaluation, category, reason, score.\n"
                        f"Do not include any prose before or after the JSON. RandomToken:{random_token}\n\n"
                        f"The file being evaluated is: {identifier}\n"
                        f"Here is the code to analyse:\n{code}\n\n"
                        f"Here is the previous evaluation of the other agent:\n{previous_eval_str}\n"
                        f"{feedback_block}"
                    )
                else:
                    user_msg = (
                        f"{fp_line}\n"
                        f"Return ONLY one JSON object with keys: file_path, evaluation, category, reason, score.\n"
                        f"Do not include any prose before or after the JSON. RandomToken:{random_token}\n\n"
                        f"Here is the code to analyse:\n{code}"
                        f"{feedback_block}"
                    )
                messages = [
                    SystemMessage(content=self.system_prompt),
                    HumanMessage(content=user_msg),
                ]

                with get_openai_callback() as cb:
                    response = _invoke_with_backoff(chat, messages)
                    raw = (getattr(response, "content", "") or "").strip()
                    payload = _parse_to_eval_payload(raw, identifier)
                    payload['file_path'] = identifier

                    sanitized_preview = _ANON_FILEPATH_RE.sub(rf'\1{identifier}\2', raw)
                    print(f"\n🟨 Claude RAW output [{identifier}] (model={self.model}):\n{sanitized_preview[:1000]}\n")

                    try:
                        # no necesitamos el objeto, solo validar forma
                        EvaluationStandalone(**payload)
                    except ValidationError:
                        # si falla validación estricta, igual guardamos payload normalizado
                        pass

                    votes.append(payload)
                    total_prompt_tokens += cb.prompt_tokens
                    total_completion_tokens += cb.completion_tokens

            final_eval = votes[0]  # si quisieras votar, cambia aquí
            result.set_evaluation(final_eval)  # dict; el runner lo serializa si hace falta
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)

        except Exception:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, code_to_evaluate: Dict[str, str], feedback_per_file: Dict[str, str] | None = None) -> Dict[str, ProcessingResult]:
        results = {}
        feedback_per_file = feedback_per_file or {}

        print("LLM Runner Claude-only")
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_id = {
                executor.submit(self.process_item, code, file_path, feedback_per_file.get(file_path, "")): file_path
                for file_path, code in code_to_evaluate.items()
            }
            for future in as_completed(future_to_id):
                identifier = future_to_id[future]
                try:
                    results[identifier] = future.result()
                except Exception:
                    results[identifier] = ProcessingResult().set_error(traceback.format_exc())
        return results
