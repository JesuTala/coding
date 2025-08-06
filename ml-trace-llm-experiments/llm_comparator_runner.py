# NEW FILE: llm_comparator_runner.py
import openai
import time
import traceback
from concurrent.futures import as_completed, ProcessPoolExecutor
from typing import Optional
from experiment_utils import EvaluationStandalone, is_vertex_ai
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd

# muttley HTTP URL
openai.api_base = 'http://localhost:5436/v1'
openai.api_key = ''
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'

headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com'
}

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
            votes = []

            matched_row = self.comparison_df[self.comparison_df["file_path"] == identifier]
            if matched_row.empty:
                raise ValueError(f"No comparison entry found for {identifier}")
            row = matched_row.iloc[0]
            comparison_str = f"""
file_path: {row['file_path']}

LLM 1:
  - Evaluation: {row['evaluation_1']}
  - Category: {row['category_1']}
  - Reason: {row['reason_1']}
  - Score: {row['score_1']}

LLM 2:
  - Evaluation: {row['evaluation_2']}
  - Category: {row['category_2']}
  - Reason: {row['reason_2']}
  - Score: {row['score_2']}
            """

            for _ in range(self.times):
                chat = ChatOpenAI(
                    model=self.model,
                    base_url=openai.api_base,
                    api_key='dummy',
                    organization=openai.organization if not is_vertex_ai(self.model) else 'd6190288-07ae-445b-91e6-2cfd6894fd0c',
                    default_headers=headers,
                    temperature=self.temperature,
                    max_tokens=5000,
                )
                if self.structured_output:
                    chat = chat.with_structured_output(EvaluationStandalone)

                messages = [
                    SystemMessage(content=self.system_prompt),
                    HumanMessage(content=f"Compare the following evaluations and choose the most accurate one based on rules. Output a structured standalone evaluation.\n\n{comparison_str}")
                ]

                with get_openai_callback() as cb:
                    response = chat.invoke(messages)
                    total_prompt_tokens += cb.prompt_tokens
                    total_completion_tokens += cb.completion_tokens
                    votes.append(response)

            final_response = votes[0]  # could vote/count if needed
            result.set_evaluation(final_response)
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)

        except Exception as e:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, file_paths: list[str]) -> dict[str, ProcessingResult]:
        results = {}
        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_id = {executor.submit(self.process_item, path): path for path in file_paths}
            for future in as_completed(future_to_id):
                identifier = future_to_id[future]
                try:
                    results[identifier] = future.result()
                except Exception:
                    results[identifier] = ProcessingResult().set_error(traceback.format_exc())
        return results
