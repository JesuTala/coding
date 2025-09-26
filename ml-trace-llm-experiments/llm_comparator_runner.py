# llm_comparator_runner.py
import openai
import time
import traceback
from concurrent.futures import as_completed, ThreadPoolExecutor
from experiment_utils import EvaluationStandalone, is_vertex_ai
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd
import json
from pydantic import ValidationError
from typing import Dict, Any, Optional, List
import random
# ---------------------------------------------------------------------
# Muttley / RPC setup (mirrors llm_runner.py)
# ---------------------------------------------------------------------
openai.api_base = 'http://localhost:5436/v1'
# api_key can't be empty so set some dummy value here.
openai.api_key = ''
# Set team uOwn UUID
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'

# Set RPC headers
headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com'  # use genai-api_uberinternal_com if you don't have a caller service configured yet
}

# ---------------------------------------------------------------------
# Helper utilities (kept minimal)
# ---------------------------------------------------------------------
def _extract_json_from_backticks(text: str) -> Optional[str]:
    """
    Only used in non-Claude + non-structured path as a light fallback.
    """
    import re
    if not text:
        return None
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else None

def _extract_balanced_json(text: str) -> Optional[str]:
    """
    Only used in non-Claude + non-structured path as a light fallback.
    Does NOT coerce types or mutate payload.
    """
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
# Main evaluator (Claude-compatible, aligned with llm_runner.py)
# ---------------------------------------------------------------------
class LLMComparatorEvaluator:
    def __init__(self, model: str, system_prompt: str, structured_output: bool, times: int = 1, temperature: float = None, max_workers: int = None, comparison_df: pd.DataFrame = None):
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

            is_claude = "claude" in self.model.lower()

            chat_kwargs = {
                "model": self.model,
                "base_url": openai.api_base,
                "api_key": "dummy",
                "organization": openai.organization if not is_vertex_ai(self.model) else "d6190288-07ae-445b-91e6-2cfd6894fd0c",
                "default_headers": headers,
                "temperature": self.temperature if self.temperature is not None else 0.0,
                "top_p": 1.0,
                "max_tokens": 5000,
            }

            # Mirror llm_runner.py: add stop for non-Claude
            if not is_claude:
                chat_kwargs["stop"] = ["\n\n"]

            chat = ChatOpenAI(**chat_kwargs)

            for _ in range(self.times):
                local_chat = chat
                # Para no-Claude, permitir schema estructurado de LangChain
                if self.structured_output and not is_claude:
                    print("--------------structured_output (non-Claude)------------------")
                    local_chat = chat.with_structured_output(EvaluationStandalone)

                random_token = random.randint(1000, 9999)


                comparator_instruction = (
                    'Compare the following evaluations and choose the most accurate one based on rules. '
                    'Output a structured standalone evaluation.\n'
                    'Return ONLY JSON with keys: {"file_path","evaluation","category","reason","score"}.\n\n'
                    f'RandomeToken: {random_token}'

                )
                print(f"[DEBUG] Prompt for {identifier}:\n{comparator_instruction + comparison_str}")
                messages = [
                    SystemMessage(content=self.system_prompt),
                    HumanMessage(content=comparator_instruction + comparison_str),
                ]


                with get_openai_callback() as cb:
                    response = local_chat.invoke(messages)
                    print(f"[DEBUG] Raw model output for {identifier}:\n{getattr(response, 'content', None)}")
                    # Claude → usar parser estricto (idéntico a llm_runner.py)
                    if is_claude:
                        parsed_eval = self.safe_parse_claude_output(response, identifier)
                        print(f"[DEBUG] Parsed Claude output: {parsed_eval}")
                        try:
                            print("[DEBUG] Structured model output:")
                            print(parsed_eval.model_dump_json(indent=2))
                        except ValidationError as exc:
                            print("❌ ValidationError from Pydantic:")
                            for err in exc.errors():
                                print(f"  • type: {err['type']}")
                                print(f"    msg: {err['msg']}")
                                print(f"    input: {repr(err['input'])}")
                            raise
                    else:
                        # no-Claude
                        if self.structured_output:
                            # structured_output ya regresa EvaluationStandalone
                            parsed_eval = response
                        else:
                            # Camino no estructurado: intentar JSON estricto
                            raw = (getattr(response, "content", "") or "").strip()
                            if not raw:
                                raise ValueError(f"Empty response content for {identifier!r}")
                            try:
                                parsed_eval = EvaluationStandalone.model_validate_json(raw)
                            except Exception:
                                # Fallbacks livianos: ```json o primer {...}
                                block = _extract_json_from_backticks(raw) or _extract_balanced_json(raw)
                                if not block:
                                    raise
                                payload = json.loads(block)
                                # No coerciones de tipos; debe cumplir schema tal cual
                                if "file_path" not in payload:
                                    payload["file_path"] = identifier
                                parsed_eval = EvaluationStandalone(**payload)

                    if self.structured_output:
                        try:
                            print("[DEBUG] Structured model output:")
                            print(parsed_eval.model_dump_json(indent=2))
                        except ValidationError as exc:
                            print("❌ ValidationError from Pydantic:")
                            for err in exc.errors():
                                print(f"  • type: {err['type']}")
                                print(f"    msg: {err['msg']}")
                                print(f"    input: {repr(err['input'])}")
                            raise
                    else:
                        if hasattr(response, "content"):
                            print(f"[DEBUG] Raw model output:\n{repr(response.content)}")

                    votes.append(parsed_eval)
                    total_prompt_tokens += cb.prompt_tokens
                    total_completion_tokens += cb.completion_tokens

            final_eval = votes[0]  # Pydantic EvaluationStandalone
            # ✅ Guardar JSON string (no objeto) para evitar llm_output vacío
            result.set_evaluation(final_eval.model_dump_json())
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)

        except Exception:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, file_paths: List[str]) -> Dict[str, ProcessingResult]:
        results = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            print("--------------file_paths------------------")
            print(file_paths)
            print("--------------file_paths------------------")
            future_to_id = {executor.submit(self.process_item, path): path for path in file_paths}
            print(f"Processing {len(future_to_id)} items with {self.max_workers} workers...")
            # Recoger resultados a medida que se completen
            print("--------------future_to_id------------------")
            print(future_to_id)
            print("--------------future_to_id------------------")
            print("Waiting for futures to complete...")
            # Asynchronous collection of results
            for future in as_completed(future_to_id):
                identifier = future_to_id[future]
                print(f"Processing result for {identifier}...")
                try:
                    results[identifier] = future.result()
                except Exception:
                    results[identifier] = ProcessingResult().set_error(traceback.format_exc())
        return results

    # -----------------------------------------------------------------
    # Claude-safe parser (idéntico a llm_runner.py; sin fallbacks)
    # -----------------------------------------------------------------
    def safe_parse_claude_output(self, response, file_path: Optional[str] = None) -> EvaluationStandalone:
        """
        Parse Claude's stringified JSON output into a structured Pydantic model,
        normalizing common type/case issues (e.g., int score -> str).
        """
        import json

        raw = getattr(response, "content", None)
        if raw is None:
            raise ValueError("Response object has no 'content' attribute")

        parsed = json.loads(raw)

        # Some Anthropic SDKs wrap JSON in {"content": {...}}
        if isinstance(parsed, dict) and set(parsed.keys()) == {"content"} and isinstance(parsed["content"], dict):
            parsed = parsed["content"]

        # ---- NORMALIZE FIELDS (critical) ---------------------------------
        # Ensure all required fields exist
        required = list(EvaluationStandalone.model_fields.keys())
        missing = [f for f in required if f not in parsed]
        if missing:
            # allow file_path to be injected if missing
            if "file_path" in missing:
                parsed["file_path"] = file_path or "unknown"
                missing.remove("file_path")
            if missing:
                raise ValueError(f"Missing required fields in Claude output: {missing}\n→ parsed = {parsed}")

        # 1) score must be a STRING in your schema → coerce int/float to str
        if "score" in parsed and not isinstance(parsed["score"], str):
            parsed["score"] = str(parsed["score"])

        # 2) Make sure the others are strings (defensive)
        for k in ("evaluation", "category", "reason", "file_path"):
            if k in parsed and parsed[k] is not None and not isinstance(parsed[k], str):
                parsed[k] = str(parsed[k])

        # 3) Optional: trim whitespace / uppercase evaluation for consistency
        if "evaluation" in parsed and isinstance(parsed["evaluation"], str):
            parsed["evaluation"] = parsed["evaluation"].strip().upper()

        # ------------------------------------------------------------------
        return EvaluationStandalone(**parsed)
    # ---------------------------------------------------------------------