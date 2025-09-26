# experiment_runner.py
import os
import glob
import json
import traceback
from datetime import datetime
from typing import List, Dict

import pandas as pd

from llm_runner import LLMEvaluator
from llm_comparator_runner import LLMComparatorEvaluator
from golden_data_db import DataSet, GoldenDatasetDatabase
import sys
sys.path.append('/home/mtala/mtala_nfs/ml-trace-llm-experiments')

from experiment_db import LLMExperimentDatabase, ExperimentStatus, ExperimentBuilder
from experiment_utils import supports_structured_output, RiskCategory
import metrics


GOLDEN_LABEL_PATH= "/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/golden_labels.csv"
RESULTS_PATH = "/home/mtala/mtala_nfs/ml-trace-llm-experiments/different_methods/gpt_5/results"

class ExperimentRunner:
    def __init__(
        self,
        model_name: str,
        system_prompt: str,
        description: str,
        categories: List[RiskCategory],
        datasets: List[DataSet],
        times: int = 1,
        temperature: str = None,
        seed: int = None,
        show_metrics: bool = True,
        evaluating: bool = False,
        mix: bool = False,
    ):
        print("Exp Runner GPT 5.0")

        if not categories:
            raise ValueError("categories must be provided")
        if len(categories) > 1:
            print("Multiple categories provided - Categories will be evaluated together")
        if not datasets:
            raise ValueError("dataset must be provided")
        if not model_name or not model_name.strip():
            raise ValueError("model name must be provided")
        if not system_prompt or not system_prompt.strip():
            raise ValueError("prompt must be provided")

        self.model_name = model_name
        self.system_prompt = system_prompt
        self.description = description
        self.categories = categories
        self.datasets = datasets
        self.temperature = temperature
        self.seed = seed
        self.show_metrics = show_metrics
        self.times = times
        self.evaluating = evaluating
        self.mix = mix

    # ----------------------------- utilidades -----------------------------

    def load_dataset(self) -> Dict[str, str]:
        with GoldenDatasetDatabase() as golden_db:
            data = golden_db.get_cleaned_data(self.datasets)
        return data


    def load_gold_file_paths(self, golden_path: str) -> set:
        df = pd.read_csv(golden_path)
        df.columns = df.columns.str.strip().str.lower()
        return set(df["file_path"].str.strip())

    def _latest_first_llm_csv(self) -> str:
        files = glob.glob(f'{RESULTS_PATH}/eval_*.csv')
        if not files:
            raise FileNotFoundError("No previous first LLM result files found.")
        return max(files, key=os.path.getctime)

    # ----------------------------- saves ---------------------------------

    def save_results_to_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        data = []
        gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)

        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue
            info = getattr(result, 'evaluation', None)
            if not info:
                continue

            # info es Pydantic (structured_output=True) o JSON string (si cambiaste)
            evaluation = getattr(info, 'evaluation', None)
            category = getattr(info, 'category', None)
            reason = getattr(info, 'reason', None)
            score = getattr(info, 'score', None)

            if isinstance(reason, str):
                reason = reason.replace('\n', ' ').replace('\r', ' ').strip()

            data.append([file_path, str(evaluation), str(category), str(reason), str(score)])

        df = pd.DataFrame(data, columns=['file_path', 'evaluation', 'category', 'reason', 'score'])
        out = f'{RESULTS_PATH}/eval_{ts}.csv'
        df.to_csv(out, index=False)
        print(f"✅ First LLM results saved to: {out}")

    # Diff between LLM Comparator and evaluator
    def save_comparison_results_to_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        data = []
        gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)

        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue
            info = getattr(result, 'evaluation', None)
            if not info:
                continue

            assessment = getattr(info, 'evaluation_assessment', "")
            prev_eval = getattr(info, 'evaluation_prev_llm', "")
            category = getattr(info, 'category', "")
            reason = getattr(info, 'reason', "")
            score = getattr(info, 'score', "")

            if isinstance(reason, str):
                reason = reason.replace('\n', ' ').replace('\r', ' ').strip()

            data.append([file_path, assessment, prev_eval, category, reason, score])

        df = pd.DataFrame(
            data,
            columns=['file_path', 'Evaluation assessment', 'Evaluation previous LLM', 'Category', 'Reason', 'Score']
        )
        out = f'{RESULTS_PATH}/diff_{ts}.csv'
        df.to_csv(out, index=False, escapechar='\\', quoting=1)
        print(f"✅ Comparison (evaluating) results saved to: {out}")

    # When there is a comparator + 2 evaluations
    def save_comparator_results_to_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        data = []
        gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)

        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue

            raw_info = getattr(result, 'evaluation', None)
            if not raw_info:
                continue

            # El comparador guarda JSON string (o dict). Normalizamos:
            try:
                payload = json.loads(raw_info) if isinstance(raw_info, str) else dict(raw_info)
            except Exception as e:
                print(f"[WARN] Could not parse comparator output for {file_path}: {e}")
                continue

            evaluation = payload.get("evaluation", "")
            category = payload.get("category", "")
            reason = str(payload.get("reason", "")).replace("\n", " ").replace("\r", " ").strip()
            score = payload.get("score", "")

            data.append([file_path, evaluation, category, reason, score])

        df = pd.DataFrame(data, columns=['file_path', 'evaluation', 'category', 'reason', 'score'])
        out = f'{RESULTS_PATH}/comparator_{ts}.csv'
        df.to_csv(out, index=False, escapechar='\\', quoting=1)
        print(f"✅ Comparator results saved to: {out}")

    # ----------------------------- main ----------------------------------

    def run_experiment(self) -> int:
        with LLMExperimentDatabase() as db:
            experiment = (
                ExperimentBuilder(categories=self.categories)
                .set_system_prompt(self.system_prompt)
                .set_model_name(self.model_name)
                .set_description(self.description)
                .set_temperature(self.temperature)
                .set_seed(self.seed)
                .set_status(ExperimentStatus.RUNNING)
            )

            code_to_evaluate = self.load_dataset()
            gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)

            loaded_count = len(code_to_evaluate)
            code_to_evaluate = {fp: code for fp, code in code_to_evaluate.items() if fp in gold_paths}
            kept_count = len(code_to_evaluate)
            skipped_count = loaded_count - kept_count
            print(f"[Filter] Gold paths: {len(gold_paths)} | Loaded: {loaded_count} | Kept: {kept_count} | Skipped: {skipped_count}")

            experiment_id = db.upsert_experiment(experiment)
            experiment.set_experiment_id(experiment_id)
            print(f"Created experiment {experiment_id}")

            structured_output = supports_structured_output(self.model_name)
            latest_file_df = None

            try:
                if self.evaluating:
                    latest = self._latest_first_llm_csv()
                    latest_file_df = pd.read_csv(latest)
                    print(f"FIRST LLM FILE BEING USED: {latest}")

                    evaluator = LLMEvaluator(
                        model=self.model_name,
                        system_prompt=self.system_prompt,
                        structured_output=structured_output,
                        times=self.times,
                        second_llm_output=latest_file_df,
                    )
                    final_results = evaluator.execute(code_to_evaluate=code_to_evaluate)
                    self.save_comparison_results_to_csv(final_results)
                    evaluation_results = final_results

                elif self.mix:
                    print("Running comparator mode (mix=True) with LLMComparatorEvaluator...")
                    # tomar dos últimos outputs del primer LLM
                    result_files = glob.glob(f'{RESULTS_PATH}/eval_*.csv')
                    if len(result_files) < 2:
                        raise ValueError("Need at least two previous LLM result files to run comparison.")
                    sorted_files = sorted(result_files, key=os.path.getctime, reverse=True)
                    df1 = pd.read_csv(sorted_files[0])
                    df2 = pd.read_csv(sorted_files[1])
                    comparison_df = df1.merge(df2, on="file_path", suffixes=("_1", "_2"))
                    gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)
                    before = len(comparison_df)
                    comparison_df = comparison_df[comparison_df["file_path"].isin(gold_paths)].copy()
                    file_paths = comparison_df["file_path"].tolist()
                    print(f"[Filter|Comparator] kept {len(file_paths)} / {before} rows after filtering by golden labels")
                    if not file_paths:
                        raise ValueError("No comparator file_paths remain after filtering by golden labels.")

                    evaluator = LLMComparatorEvaluator(
                        model=self.model_name,
                        system_prompt=self.system_prompt,
                        structured_output=structured_output,
                        times=self.times,
                        comparison_df=comparison_df,
                    )
                    evaluation_results = evaluator.execute(file_paths)
                    self.save_comparator_results_to_csv(evaluation_results)

                else:
                    evaluator = LLMEvaluator(
                        model=self.model_name,
                        system_prompt=self.system_prompt,
                        structured_output=structured_output,
                        times=self.times,
                    )
                    evaluation_results = evaluator.execute(code_to_evaluate=code_to_evaluate)
                    self.save_results_to_csv(evaluation_results)

                # persistir resultados en DB
                for key, value in evaluation_results.items():
                    code_identifier = key
                    llm_output = ''
                    info = getattr(value, "evaluation", None)
                    if info is not None:
                        try:
                            if hasattr(info, "model_dump_json"):
                                llm_output = info.model_dump_json()
                            elif hasattr(info, "content"):
                                llm_output = info.content
                            elif isinstance(info, (dict, list)):
                                llm_output = json.dumps(info)
                            else:
                                llm_output = str(info)
                        except Exception as e:
                            print(f"[WARN] Failed to serialize llm_output for {code_identifier}: {e}")

                    db.add_result(
                        experiment_id=experiment_id,
                        code_identifier=code_identifier,
                        llm_output=llm_output,
                        error=value.error,
                        latency_ms=value.latency * 100,
                        token_count_prompt=value.prompt_tokens,
                        token_count_output=value.completion_tokens,
                    )

                experiment.set_status(ExperimentStatus.COMPLETE)
                if self.evaluating and latest_file_df is None:
                    raise ValueError("Expected previous evaluation file but none was found.")
                if not self.evaluating and latest_file_df is not None:
                    raise ValueError("First evaluation should not have a previous output file loaded.")

            except Exception:
                print(f'Failed: with {traceback.format_exc()}')
                experiment.set_status(ExperimentStatus.RUN_FAILURE).set_error(traceback.format_exc())
            finally:
                experiment_id = db.upsert_experiment(experiment)
                try:
                    if self.show_metrics:
                        metrics.Metrics().evaluate_all(
                            [experiment_id], evaluating=self.evaluating, show_differences=True, debug_info=True
                        )
                finally:
                    return experiment_id
