# llm_runner.py
import openai
import time
import traceback
from concurrent.futures import as_completed, ThreadPoolExecutor
from typing import Optional, Dict
import sys
sys.path.append('/home/mtala/mtala_nfs/ml-trace-llm-experiments')

from experiment_utils import EvaluationStandalone, EvaluationWithComparison, is_vertex_ai
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd
from pydantic import ValidationError
import json

# ---------------------------------------------------------------------
# Muttley / RPC setup
# ---------------------------------------------------------------------
openai.api_base = 'http://localhost:5436/v1'
openai.api_key = ''  # dummy
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'

headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com'
}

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
# Main evaluator (OpenAI-only)
# ---------------------------------------------------------------------
class LLMEvaluator:
    """
    Procesa un dict {file_path: code} en paralelo y devuelve resultados.
    """
    def __init__(self, model: str, system_prompt: str, structured_output: bool,
                 times: int = 1, temperature: float = None,
                 max_workers: int = None, second_llm_output: pd.DataFrame = None):
        self.max_workers = max_workers
        self.model = model
        self.temperature = temperature
        self.system_prompt = system_prompt
        self.structured_output = structured_output
        self.times = times
        self.second_llm_output = second_llm_output

    def process_item(self, code: str, identifier: str) -> ProcessingResult:
        result = ProcessingResult()
        try:
            start_time = time.time()
            total_prompt_tokens = 0
            total_completion_tokens = 0
            votes = []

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

            if self.structured_output:
                if self.second_llm_output is not None:
                    chat = chat.with_structured_output(EvaluationWithComparison)
                else:
                    chat = chat.with_structured_output(EvaluationStandalone)

            for _ in range(self.times):
                fp_line = f"FILE_PATH::{identifier}"

                if self.second_llm_output is not None:
                    matched_row = self.second_llm_output[self.second_llm_output["file_path"] == identifier]
                    if matched_row.empty:
                        previous_eval_str = "No previous evaluation available."
                    else:
                        
                        row = matched_row.iloc[0]
                        previous_eval_str = (
                            f'''"file_path": "{row["file_path"]}","evaluation": "{row["evaluation"]}","category": "{row["category"]}","reason": "{row["reason"]}"'''
                        )
                    
                    messages = [
                        SystemMessage(content=self.system_prompt),
                        HumanMessage(
                            content=f"{fp_line} - The file being evaluated is: {identifier}\nHere is the code:\n{code}\n"
                                    f"Here is the previous evaluation:\n{previous_eval_str}"
                        ),
                    ]
                else:
                    messages = [
                        SystemMessage(content=self.system_prompt),
                        HumanMessage(content=f"{fp_line} - The file being evaluated is :{fp_line} Here is the code to analyse:\n{code}"),
                    ]

                with get_openai_callback() as cb:
                    response = chat.invoke(messages)

                    if self.structured_output:
                        parsed_eval = response  # ya es EvaluationStandalone / EvaluationWithComparison
                        try:
                            print("[DEBUG] Structured model output:")
                            parsed_eval = parsed_eval.model_copy(update={"file_path": identifier})
                            print(parsed_eval.model_dump_json(indent=2))

                        except ValidationError as exc:
                            print("❌ ValidationError from Pydantic:")
                            print(exc.errors())
                            raise
                    else:
                        raw = (getattr(response, "content", None) or "").strip()
                        print(f"[DEBUG] Raw model output for {identifier}:\n{raw}")
                        parsed_eval = EvaluationStandalone.model_validate_json(raw)

                    votes.append(parsed_eval)
                    total_prompt_tokens += cb.prompt_tokens
                    total_completion_tokens += cb.completion_tokens

            final_eval = votes[0]
            result.set_evaluation(final_eval)
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)

        except Exception:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, code_to_evaluate: Dict[str, str]) -> Dict[str, ProcessingResult]:
        results = {}
        print("LLM Runner GPT 5.0")
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_id = {
                executor.submit(self.process_item, code, file_path): file_path
                for file_path, code in code_to_evaluate.items()
            }
            for future in as_completed(future_to_id):
                identifier = future_to_id[future]
                try:
                    results[identifier] = future.result()
                except Exception:
                    results[identifier] = ProcessingResult().set_error(traceback.format_exc())
        return results
