import openai
import time
import traceback
from concurrent.futures import as_completed, ProcessPoolExecutor
from typing import Optional
from experiment_utils import EvaluationStandalone, EvaluationWithComparison, is_vertex_ai
from langchain_community.callbacks.manager import get_openai_callback
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import pandas as pd

# muttley HTTP URL
openai.api_base = 'http://localhost:5436/v1'
# api_key can't be empty so set some dummy value here. Workaround generate from: https://genai-api.uberinternal.com/oidauth/offline
openai.api_key = ''
# Set team uOwn UUID
openai.organization = '7c653038-9410-4179-abf8-c6aa6ad5b5f5'


# Set RPC headers
headers = {
    'Rpc-Service': 'genai-api',
    'Rpc-Caller': 'genai-api_uberinternal_com' # use genai-api_uberinternal_com if you don't have a caller service configured yet
}

class ProcessingResult:
    """
    Using the builder pattern to build the result object
    """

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
        """Defines how the object appears in a debugging or developer-friendly way."""
        return f"ProcessingResult(evaluation={self.evaluation}, error={self.error}, latency={self.latency})"

    def __str__(self):
        """Defines how the object appears when ted."""
        return f"ProcessingResult: evaluation={self.evaluation}, Error: {self.error}, Latency: {self.latency}"


class LLMEvaluator:
    """
    A class that processes a dictionary of {identifier (str): code (str)} in parallel using ProcessPoolExecutor.
    Returns a dictionary {str: result or error}.
    """

    def __init__(self, model: str, system_prompt: str, structured_output: bool, times: int = 1, temperature: float = None, max_workers: int = None, second_llm_output: pd.DataFrame = None):
        self.max_workers = max_workers
        self.model = model
        self.temperature = temperature
        self.system_prompt = system_prompt
        self.structured_output = structured_output
        self.times = times
        self.second_llm_output = second_llm_output

    def process_item(self, code, identifier:str) -> ProcessingResult:
        """
        Function to process a single item.
        Simulates processing by sleeping and randomly failing.
        """
        result = ProcessingResult()
        #print(f"[DEBUG LLM] using: {'EvaluationWithComparison' if self.second_llm_output is not None else 'EvaluationStandalone'}")

        try:
            start_time = time.time()
            
            applicable_votes = 0
            applicable_results = []
            not_applicable_results = []

            total_prompt_tokens = 0
            total_completion_tokens = 0

            for i in range(self.times):
                chat = ChatOpenAI(
                    model=self.model,
                    base_url=openai.api_base,
                    api_key='dummy',
                    organization=openai.organization if not is_vertex_ai(self.model) else 'd6190288-07ae-445b-91e6-2cfd6894fd0c',
                    default_headers=headers,
                    temperature=self.temperature,
                    max_tokens=5000,
                    #top_p=1,
                    #model_kwargs={
                    #    "presence_penalty": 0.0,
                    #    "frequency_penalty": 0.3
                    #}
                    # model_kwargs={"top_k":3}
                    # extra_body={"guided_choice": ["DECISION_NOT_APPLICABLE", "DECISION_APPLICABLE"]}
                    )
                    # TopK = 1
                if self.structured_output:
                    if self.second_llm_output is not None:
                        chat = chat.with_structured_output(EvaluationWithComparison)
                    elif self.second_llm_output is None:
                        chat = chat.with_structured_output(EvaluationStandalone)
    
                if self.second_llm_output is not None:
                    # Try to match the code with its file_path from the DataFrame
                    matched_row = self.second_llm_output[self.second_llm_output["file_path"] == identifier]

                    if matched_row.empty:
                        previous_eval_str = "No previous evaluation available."
                    else:
                        row = matched_row.iloc[0]
                        # Build a proper previous evaluation string for the prompt
                        previous_eval_str = f'''"file_path": "{row["file_path"]}","evaluation": "{row["evaluation"]}","category": "{row["category"]}","reason": "{row["reason"]}"'''
                    messages = [
                            SystemMessage(content=self.system_prompt),
                            HumanMessage(content=f'''The file being evaluated is: {identifier} Here is the code to analyse: {code} Here is the previous evaluation of the other agent to analyse:{previous_eval_str}'''),
                        ]
                elif self.second_llm_output is None:
                    messages = [
                        SystemMessage(content=self.system_prompt),
                        HumanMessage(content=f'Here is the code to analyse {code}'),
                    ]
                

                with get_openai_callback() as cb:
                    response = chat.invoke(messages)
        
                    total_prompt_tokens += cb.prompt_tokens # input tokens
                    total_completion_tokens += cb.completion_tokens # output tokens

                    decision = getattr(response, "evaluation", None) or getattr(response, "evaluation_assessment", None)
                    if decision is None:
                        raise ValueError(f"Response object missing 'evaluation' or 'evaluation_assessment': {response}")

                    if decision.strip() in ("DECISION_APPLICABLE", "CORRECT"):
                        applicable_votes += 1
                        applicable_results.append(response)
                    else:
                        not_applicable_results.append(response)
            
            if applicable_votes > self.times // 2:
                result.set_evaluation(applicable_results[0])  # Return any applicable result
            else:
                result.set_evaluation(not_applicable_results[0])  # Return first NOT_APPLICABLE result
            result.set_prompt_tokens(total_prompt_tokens)
            result.set_completion_tokens(total_completion_tokens)
        except Exception as e:
            result.set_error(traceback.format_exc())
        finally:
            return result.set_latency(time.time() - start_time)

    def execute(self, code_to_evaluate: dict[str, str]) -> dict[str, ProcessingResult]:
        """
        Executes tasks in parallel using ProcessPoolExecutor.
        Returns a dictionary {identifier: result or error}.
        """
        results = {}

        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_id = {executor.submit(self.process_item, code, file_path): file_path for file_path, code in code_to_evaluate.items()}

            for future in as_completed(future_to_id):
                identifier = future_to_id[future]

                try:
                    result = future.result()
                    results[identifier] = result
                except Exception as e:
                    results[identifier] = ProcessingResult().set_error(
                        f"Failure with processing the future {traceback.format_exc()}"
                    )
    
            return results
