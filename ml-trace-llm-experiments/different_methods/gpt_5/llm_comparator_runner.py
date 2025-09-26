# llm_comparator_runner.py
import openai
import time
import traceback
from concurrent.futures import as_completed, ThreadPoolExecutor
import sys
sys.path.append('/home/mtala/mtala_nfs/ml-trace-llm-experiments')

from experiment_utils import EvaluationStandalone, is_vertex_ai
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd
import json
from pydantic import ValidationError
from typing import Dict, Any, Optional, List
import random
import re

# ---------------------------------------------------------------------
# Muttley / RPC setup (igual que en llm_runner.py)
# ---------------------------------------------------------------------
openai.api_base = 'http://localhost:5436/v1'
openai.api_key = ''  # dummy
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'

headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com'
}

# ---------------------------------------------------------------------
# Helpers de extracción de JSON
# ---------------------------------------------------------------------
def _extract_json_from_backticks(text: str) -> Optional[str]:
    if not text:
        return None
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else None

def _extract_balanced_json(text: str) -> Optional[str]:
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

# ---------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------
class ProcessingResult:
    def __init__(self):
        self.evaluation: Optional[str] = None
        self.error: Optional[str] = None
        self.latency: Optional[float] = None
        self.prompt_tokens: Optional[int] = None
        self.completion_tokens: Optional[int] = None

    def set_evaluation(self, evaluation: str):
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

    def __str__(self):
        return f"ProcessingResult: evaluation={self.evaluation}, Error: {self.error}, Latency: {self.latency}"

# ---------------------------------------------------------------------
# Evaluador (solo GPT/OpenAI-style)
# ---------------------------------------------------------------------
class LLMComparatorEvaluator:
    def __init__(self, model: str, system_prompt: str, structured_output: bool,
                 times: int = 1, temperature: float = None,
                 max_workers: int = None, comparison_df: pd.DataFrame = None):
        self.max_workers = max_workers
        self.model = model
        self.temperature = temperature
        self.system_prompt = system_prompt
        self.structured_output = structured_output
        self.times = times
        self.comparison_df = comparison_df

    def process_item(self, identifier: str) -> ProcessingResult:
        result = ProcessingResult()
        try:
            start_time = time.time()
            total_prompt_tokens = 0
            total_completion_tokens = 0
            votes: List[EvaluationStandalone] = []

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

            chat_kwargs = {
                "model": self.model,
                "base_url": openai.api_base,
                "api_key": "dummy",
                "organization": openai.organization if not is_vertex_ai(self.model) else "d6190288-07ae-445b-91e6-2cfd6894fd0c",
                "default_headers": headers,
                "temperature": self.temperature if self.temperature is not None else 0.0,
                "top_p": 1.0,
                "max_tokens": 5000
            }

            chat = ChatOpenAI(**chat_kwargs)

            for _ in range(self.times):
                local_chat = chat
                if self.structured_output:
                    local_chat = chat.with_structured_output(EvaluationStandalone)

                random_token = random.randint(1000, 9999)
                comparator_instruction = (
                    "Compare the following evaluations and choose the most accurate one based on rules. "
                    "Output a structured standalone evaluation.\n"
                    "Return ONLY JSON with keys: {file_path,evaluation,category,reason,score}.\n\n"
                    f"RandomToken: {random_token}\n\n"
                )

                messages = [
                    SystemMessage(content=self.system_prompt),
                    HumanMessage(content=comparator_instruction + comparison_str),
                ]

                with get_openai_callback() as cb:
                    response = local_chat.invoke(messages)
                    print(f"[DEBUG] Raw model output for {identifier}:\n{getattr(response, 'content', None)}")

                    if self.structured_output:
                        parsed_eval = response  # ya es Pydantic
                    else:
                        raw = (getattr(response, "content", "") or "").strip()
                        if not raw:
                            raise ValueError(f"Empty response content for {identifier!r}")
                        try:
                            parsed_eval = EvaluationStandalone.model_validate_json(raw)
                        except Exception:
                            block = _extract_json_from_backticks(raw) or _extract_balanced_json(raw)
                            if not block:
                                raise
                            payload = json.loads(block)
                            if "file_path" not in payload:
                                payload["file_path"] = identifier
                            parsed_eval = EvaluationStandalone(**payload)
                    
                    parsed_eval = parsed_eval.model_copy(update={"file_path": identifier})
                    votes.append(parsed_eval)
                    total_prompt_tokens += cb.prompt_tokens
                    total_completion_tokens += cb.completion_tokens

            final_eval = votes[0]
            # Guardamos JSON string (no objeto) para integrarse bien con DB
            result.set_evaluation(final_eval.model_dump_json())
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)

        except Exception:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, file_paths: List[str]) -> Dict[str, ProcessingResult]:
        results = {}
        print("LLM Comparator Runner GPT 5.0")
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            print("--------------file_paths------------------")
            print(file_paths)
            print("--------------file_paths------------------")
            future_to_id = {executor.submit(self.process_item, path): path for path in file_paths}
            for future in as_completed(future_to_id):
                identifier = future_to_id[future]
                try:
                    results[identifier] = future.result()
                except Exception:
                    results[identifier] = ProcessingResult().set_error(traceback.format_exc())
        return results
