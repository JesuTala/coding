# experiment_runner.py
import os
import traceback
from llm_runner import LLMEvaluator
from golden_data_db import DataSet, GoldenDatasetDatabase
from experiment_db import LLMExperimentDatabase, ExperimentStatus, ExperimentBuilder
from experiment_utils import supports_structured_output, RiskCategory
from typing import List
import metrics
import pandas as pd
from datetime import datetime
import glob
import json


class ExperimentRunner:
    def __init__(self, model_name: str, system_prompt: str, description: str, categories: List[RiskCategory], datasets: List[DataSet], times: int = 1, temperature: str = None, seed: int = None, show_metrics = True, evaluating=False, mix=False):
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
    def load_dataset(self)  -> dict[str, str]:
        with GoldenDatasetDatabase() as golden_db:
            return golden_db.get_cleaned_data(self.datasets)
    
    # Only the ones that dont have NOT_SURE for prohibited
    def load_gold_file_paths(self, golden_path: str) -> set:
        df = pd.read_csv(golden_path)
        df.columns = df.columns.str.strip().str.lower()
        return set(df["file_path"].str.strip())
        
    def save_results_to_csv(self, results):
        #modificar para que el resultado tenga información de la nueva evaluación y la anterior evaluación
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        print(f"results: {results}")
        data = []
        gold_paths = self.load_gold_file_paths("/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/golden_labels.csv")
        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue
            info = getattr(result, 'evaluation', None)
            evaluation = getattr(info, 'evaluation', None)
            category = getattr(info, 'category', None)
            reason = getattr(info, 'reason', None)
            score = getattr(info, 'score', None)

            if isinstance(reason, str):
                reason = reason.replace('\n', ' ').replace('\r', ' ').strip()


            data.append([file_path, str(evaluation), str(category), str(reason), str(score)])

            #print(f"file_path: {file_path}, category: {category}, reason: {reason}, error: {error}, latency: {latency}")
        df = pd.DataFrame(data, columns=['file_path','evaluation', 'category', 'reason', 'score'])
        df.to_csv(f'/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/results_first_llm_{timestamp}.csv', index=False)

        print(f"-------------File saved in {timestamp}-------------------")
    
    def save_comparison_results_to_csv(self, results):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        data = []
        gold_paths = self.load_gold_file_paths("/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/golden_labels.csv")
        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue
            info = getattr(result, 'evaluation', None)

            if not info:
                continue

            assessment = getattr(info, 'evaluation_assessment', None)
            prev_eval = getattr(info, 'evaluation_prev_llm', None)
            category = getattr(info, 'category', None)
            reason = getattr(info, 'reason', None)
            score = getattr(info, 'score', None)

            if isinstance(reason, str):
                reason = reason.replace('\n', ' ').replace('\r', ' ').strip()

            data.append([file_path, assessment, prev_eval, category, reason, score])

        df = pd.DataFrame(data, columns=[
            'file_path', 'Evaluation assessment', 'Evaluation previous LLM', 'Category', 'Reason', 'Score'
        ])
        df.to_csv(f'/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/results_evaluating_{timestamp}.csv',
                index=False, escapechar='\\', quoting=1)
        print(f"-------------File saved in {timestamp}-------------------")


    def save_final_results_to_csv(self, results):
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        data = []
        gold_paths = self.load_gold_file_paths("/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/golden_labels.csv")

        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue

            info = getattr(result, 'evaluation', None)
            if not info:
                continue

                # Detect whether it's LLM2 (has evaluation_assessment) or LLM1
            if hasattr(info, "evaluation_assessment") and hasattr(info, "evaluation_prev_llm"):
                # LLM2 case
                assessment = info.evaluation_assessment
                prev_eval = info.evaluation_prev_llm
                if assessment == "CORRECT":
                    evaluation_final = prev_eval
                elif assessment == "INCORRECT":
                    evaluation_final = (
                        "DECISION_NOT_APPLICABLE" if prev_eval == "DECISION_APPLICABLE"
                        else "DECISION_APPLICABLE" if prev_eval == "DECISION_NOT_APPLICABLE"
                        else "INVALID"
                    )
                else:
                    evaluation_final = "INVALID"
            else:
                # LLM1 case
                assessment = ""
                prev_eval = ""
                evaluation_final = getattr(info, "evaluation", None)
            category = getattr(info, "category", None)
            reason = getattr(info, "reason", None)
            if isinstance(reason, str):
                reason = reason.replace('\n', ' ').replace('\r', ' ').strip()

            data.append([
                file_path,
                assessment,
                prev_eval,
                evaluation_final,
                category,
                reason
            ])

        df = pd.DataFrame(data, columns=[
            "file_path",
            "Evaluation assessment",
            "Evaluation previous LLM",
            "Final Evaluation",
            "Category",
            "Reason"
        ])

        output_path = f"/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/results_hybrid_final_{timestamp}.csv"
        df.to_csv(output_path, index=False, escapechar='\\', quoting=1)
        print(f"✅ Final hybrid results saved to: {output_path}")
    
    def save_comparator_results_to_csv(self, results):
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        data = []
        gold_paths = self.load_gold_file_paths("/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/golden_labels.csv")

        for file_path, result in results.items():
            if file_path not in gold_paths:
                continue

            raw_info = getattr(result, 'evaluation', None)
            if not raw_info:
                continue
            
            try:
                payload = json.loads(raw_info) if isinstance(raw_info, str) else dict(raw_info)
            except Exception as e:
                print(f"[WARN] Could not parse comparator output for {file_path}: {e}")
                continue

            evaluation = payload.get("evaluation", "")
            category   = payload.get("category", "")
            reason     = str(payload.get("reason", "")).replace("\n", " ").replace("\r", " ").strip()
            score      = payload.get("score", "")

            data.append([file_path, evaluation, category, reason, score])

        df = pd.DataFrame(data, columns=['file_path','evaluation', 'category', 'reason', 'score'])
        output_path = f'/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/results_comparator_llm_{timestamp}.csv'
        df.to_csv(output_path, index=False, escapechar='\\', quoting=1)
        print(f"✅ Comparator results saved to: {output_path}")

    def run_experiment(self) -> int:

        with LLMExperimentDatabase() as db:
            experiment = (
            ExperimentBuilder(categories = self.categories)
                .set_system_prompt(self.system_prompt)
                .set_model_name(self.model_name)
                .set_description(self.description)
                .set_temperature(self.temperature)
                .set_seed(self.seed)
                .set_status(ExperimentStatus.RUNNING)
            )

            code_to_evaluate = self.load_dataset()

            experiment_id = db.upsert_experiment(experiment)
            experiment.set_experiment_id(experiment_id)
            print(f"Created experiment {experiment_id}")

            structured_output=supports_structured_output(self.model_name)

            latest_file_df = None


            try:
                if self.evaluating:
                    results_first_llm = glob.glob(f'/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/results_first_llm_*.csv')
                    latest_file = max(results_first_llm, key=os.path.getctime) 
                    latest_file_df = pd.read_csv(latest_file) 
                    print(f"FIRST LLM FILE BEING USED: {latest_file}")

                    evaluator = LLMEvaluator(
                        model=self.model_name,
                        system_prompt=self.system_prompt,
                        structured_output=structured_output,
                        times=self.times,
                        second_llm_output=latest_file_df
                    )
                    final_results = evaluator.execute(code_to_evaluate=code_to_evaluate)
                    
    

                    self.save_comparison_results_to_csv(final_results)
                    evaluation_results = final_results
                    # Use final_results for database processing in evaluation mode


                elif self.evaluating is False:
                    if hasattr(self, "mix") and self.mix:
                        from llm_comparator_runner import LLMComparatorEvaluator
                        print("Running with mix=True using LLMComparatorEvaluator2.0...")

                        # Find latest two result files
                        result_files = glob.glob('/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/results_first_llm_*.csv')
                        if len(result_files) < 2:
                            raise ValueError("Need at least two previous LLM result files to run comparison.")

                        sorted_files = sorted(result_files, key=os.path.getctime, reverse=True)
                        latest_file = sorted_files[0]
                        second_latest_file = sorted_files[1]

                        df1 = pd.read_csv(latest_file)
                        df2 = pd.read_csv(second_latest_file)

                        print(f"Using latest LLM output: {latest_file}")
                        print(f"Using second latest LLM output: {second_latest_file}")

                        # Merge on file_path with suffixes
                        comparison_df = df1.merge(
                            df2,
                            on="file_path",
                            suffixes=("_1", "_2")
                        )

                        file_paths = comparison_df["file_path"].tolist()

                        evaluator = LLMComparatorEvaluator(
                            model=self.model_name,
                            system_prompt=self.system_prompt,
                            structured_output=structured_output,
                            times=self.times,
                            comparison_df=comparison_df
                        )

                        evaluation_results = evaluator.execute(file_paths)
                        self.save_comparator_results_to_csv(evaluation_results)

                    else:
                        evaluator = LLMEvaluator(model=self.model_name, system_prompt=self.system_prompt, structured_output=structured_output, times=self.times)
                        evaluation_results = evaluator.execute(code_to_evaluate=code_to_evaluate)
                        self.save_results_to_csv(evaluation_results)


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
                        experiment_id = experiment_id,
                        code_identifier = code_identifier,
                        llm_output = llm_output,
                        error = value.error,
                        latency_ms = value.latency * 100,
                        token_count_prompt = value.prompt_tokens,
                        token_count_output = value.completion_tokens
                    )

                experiment.set_status(ExperimentStatus.COMPLETE)
                if self.evaluating and latest_file_df is None:
                    raise ValueError("Expected previous evaluation file but none was found.")
                if not self.evaluating and latest_file_df is not None:
                    raise ValueError("First evaluation should not have a previous output file loaded.")
                    
            except Exception as e:
                print(f'Failed: with {traceback.format_exc()}')
                experiment.set_status(ExperimentStatus.RUN_FAILURE).set_error(traceback.format_exc())
            finally:
                experiment_id = db.upsert_experiment(experiment)
                try:
                    if self.show_metrics:
                        metrics.Metrics().evaluate_all([experiment_id], evaluating=self.evaluating, show_differences=True, debug_info=True)
                finally:
                    return experiment_id
    