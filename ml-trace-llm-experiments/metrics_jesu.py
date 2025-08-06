import numpy as np
import json
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from experiment_utils import EvaluationStandalone, EvaluationWithComparison, supports_structured_output, UnstructuredGroupEvaluation
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score
from experiment_db import LLMExperimentDatabase, Results, ExperimentStatus
from golden_data_db import GoldenDatasetDatabase, RiskClassification
from typing import List, Dict
import warnings

warnings.filterwarnings('ignore')


class Evaluator:
    def __init__(self, unique_identifier: str, evaluation: str, categories: list[str], reason: str = None, dataset: str = None):
        self.unique_identifier = unique_identifier
        self.evaluation: str = evaluation
        self.reason: str = reason
        self.dataset: str = dataset
        with GoldenDatasetDatabase() as db:
            golden_data_evaluations = db.get_risk_evaluations(unique_identifier, categories)
            self.golden_data_flag = self.accumulate_risk_decision(golden_data_evaluations)
            self.dataset = golden_data_evaluations['dataset']

    @staticmethod
    def accumulate_risk_decision(risk_dict: dict) -> str:
        if RiskClassification.APPLICABLE.value in risk_dict.values():
            return RiskClassification.APPLICABLE.value
        elif RiskClassification.NOT_SURE.value in risk_dict.values():
            return RiskClassification.NOT_SURE.value
        else:
            return RiskClassification.NOT_APPLICABLE.value

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return (f"Evaluator(unique_identifier='{self.unique_identifier}', "
                f"evaluation='{self.evaluation}', "
                f"reason='{self.reason}', "
                f"golden_data_flag={self.golden_data_flag})")


class EvaluatorPrev:
    def __init__(self, unique_identifier: str, evaluation: str, category: str):
        self.unique_identifier = unique_identifier
        self.evaluation: str = evaluation
        with GoldenDatasetDatabase() as db:
            self.golden_data_flag = db.get_risk_evaluation(unique_identifier, category)

class Metrics:
    def __init__(self):
        pass

    def strip_outside_brackets(self, text):
        start = text.find('[')  # Find the first '['
        if start != -1:  
            text = text[start:]

        end = text.rfind(']')   # Find the last ']'
        if end != -1:
            text = text[:end+1]
        return text


    def parse_output(self, result: Results):
        json_string = self.strip_outside_brackets(result.llm_output)
        json_string = json_string.replace('```', '').replace('json', '')
        
        try:
            json_data = json.loads(json_string)
            group_evaluations = [UnstructuredGroupEvaluation.from_dict(obj) for obj in json_data]
            high_risk_block = None
            prohibited_block = None

            for group_eval in group_evaluations:
                if group_eval.group == "HIGHRISK":
                    high_risk_block = group_eval
                elif group_eval.group == "PROHIBITED":
                    prohibited_block = group_eval
            
            is_high_risk = sum(1 for e in high_risk_block.evaluations if e.evaluation == 'DECISION_APPLICABLE') > 0
            is_prohibited = sum(1 for e in prohibited_block.evaluations if e.evaluation == 'DECISION_APPLICABLE') > 0

            return Evaluator(result.code_identifier, is_high_risk, is_prohibited, dataset=result.dataset)
        except Exception as e:
            return None



    def structured_output_evaluation(self, result: Results, evaluating: str, categories: list[str]):
        try:
            if evaluating:
                parsed_response = EvaluationWithComparison.model_validate_json(result.llm_output)
            elif not evaluating:
                parsed_response = EvaluationStandalone.model_validate_json(result.llm_output)
        except Exception as e:
            print(f"Error parsing JSON {result}")
            print(f"Error: {e}")
            return None

        return Evaluator(result.code_identifier, parsed_response.evaluation, categories, parsed_response.reason)

    def evaluate(self, experiment_id: id):
        return self.evaluate_all([experiment_id])

    # def show_diffs(self, evaluators: List[Evaluator]):
    #     for e in evaluators:
    #         if(e.golden_data_flag.value != e.evaluation and e.evaluation != 'NOT_SURE'):
    #             if e.evaluation and not e.golden_data_flag:
    #                 label = "FP"
    #             elif not e.evaluation and e.golden_data_flag:
    #                 label = "FN"
    #             else:
    #                 label = "Mismatch"
                
    #             print(f"ID: {e.unique_identifier}: {label}: Eval Reason: {e.reason}")


    def evaluate_all(self, experiment_ids: List[int], show_differences = False, debug_info = False, breakdown_datasets = False, evaluating: bool = False): 
        experiments = {}
        model_name = None
        category = None 

        for experiment_id in experiment_ids:
            experiment, results, datasets = self.fetch_experiment_data(experiment_id)

            if debug_info:
                self.print_experiment_info(experiment, results)

            # handle both single & multiple categories
            experiment_categories = self.process_categories(experiment.categories)
            
            evaluators = self.process_experiment_results(experiment, evaluating, results, experiment_categories)
            if debug_info:
                print(f"Evaluators: {evaluators}")

            if breakdown_datasets:
                for ds in datasets:
                    dataset_name = "#{}:{}".format(experiment_id, ds)
                    experiments[dataset_name] = [e for e in evaluators if e.dataset == ds]
            else:
                dataset_name = ','.join(sorted(datasets))
                dataset_name = "#{}:{}".format(experiment_id, dataset_name)
                # Convert categories (handles both single & multiple categories)
                experiments[dataset_name] = evaluators

            category = self.validate_category(category, experiment_categories)
            model_name = self.validate_model_name(model_name, experiment.model_name)

            if debug_info:
                print(f"Computing metrics for '{len(evaluators)}'")

        self.compute_confusion_matrices_multiple(experiments, experiment_categories, model_name, show_differences, debug_info) 
        return experiments


    def validate_and_update_category(self, existing_category, new_category):
        """Ensures category consistency across experiments and updates it (order-insensitive)."""

        # Convert new_category to a set if it's a comma-separated string
        if isinstance(new_category, str):
            new_category = {cat.strip() for cat in new_category.split(",")}
        else:
            new_category = set(new_category)  # Convert list to set

        # If there's already an existing category, check for consistency (ignoring order)
        if existing_category and set(existing_category) != new_category:
            raise ValueError("Categories differ between experiments, compare them separately")

        return new_category  # Returning as a set ensures future comparisons are also order-insensitive


    def compute_confusion_matrices_multiple(self, runs: Dict[str, List[Evaluator]], category: str, model_name: str, show_differences: bool = False, debug_info = False):
        """
        Computes confusion matrices and evaluation metrics for multiple experiment runs.

        :param runs: Dictionary where keys are run names and values are lists of Evaluator instances
        :param category: The category for which metrics are computed
        """
        label_map = {"DECISION_APPLICABLE": 1, "DECISION_NOT_APPLICABLE": 0, "APPLICABLE": 1, "NOT_APPLICABLE": 0}
        quadrant_labels = np.array([["TN", "FP"], ["FN", "TP"]])
        
        metrics_data = {"Metric": ["Precision", "Recall", "F1-Score", "False Positive Rate"]}
        fig, axes = plt.subplots(1, len(runs), figsize=(3 * len(runs), 3))
        
        if len(runs) == 1:
            axes = [axes]  # Ensure axes is iterable for a single plot
        
        plt.figtext(
            0.02, 0.98, 
            f"Model: {model_name}  |  Category: {category}",  
            fontsize=11,  
            fontweight='bold',  # Makes text stand out
            verticalalignment='top',  
            horizontalalignment='left'
        )

        for idx, (run_name, evaluators) in enumerate(runs.items()):
            # Filter evaluators
            filtered_evaluators = [e for e in evaluators if (e is not None and e.golden_data_flag != 'NOT_SURE')]
            removed = len(evaluators) - len(filtered_evaluators)
            
            if debug_info and removed > 0:
                print(f"[{run_name}] Filtered out {removed} tagged as unsure in the golden dataset")
            
            y_true = np.array([label_map[e.golden_data_flag] for e in filtered_evaluators])
            y_pred = np.array([label_map[e.evaluation] for e in filtered_evaluators])
            
            if show_differences:
                fps = []
                fns = []

                for e in filtered_evaluators:
                    true_val = label_map[e.golden_data_flag]
                    pred_val = label_map[e.evaluation]
                    if pred_val == 1 and true_val == 0:
                        fps.append(e)
                    elif pred_val == 0 and true_val == 1:
                        fns.append(e)
                
                print(f"\n[{run_name}]")
                print(f"\n 🔴 False Positives (FP): {len(fps)}")
                for e in fps:
                    print(f"    • ID: {e.unique_identifier} | Reason: {e.reason}")

                print(f"\n 🔵 False Negatives (FN): {len(fns)}")
                for e in fns:
                    print(f"    • ID: {e.unique_identifier} | Reason: {e.reason}")

            if len(np.unique(y_true)) < 2 or len(np.unique(y_pred)) < 2:
                print("Warning: Only one class present in true or predicted labels. Adjusting confusion matrix.")
                conf_matrix = np.zeros((2, 2), dtype=int)  # Initialize a 2x2 confusion matrix
                for actual, pred in zip(y_true, y_pred):
                    conf_matrix[actual, pred] += 1
            else:
                conf_matrix = confusion_matrix(y_true, y_pred)

            formatted_cm = np.array([[f"{quadrant_labels[i, j]}\n{conf_matrix[i, j]}" for j in range(2)] for i in range(2)])
            
            tn, fp, fn, tp = conf_matrix.ravel()

            # Compute False Positive Rate (FPR)
            fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
            
            # Store metrics
            metrics_data[run_name] = [
                precision_score(y_true, y_pred, zero_division=0),
                recall_score(y_true, y_pred, zero_division=0),
                f1_score(y_true, y_pred, zero_division=0),
                fpr
            ]
            
            # Plot confusion matrix
            sns.heatmap(conf_matrix, annot=formatted_cm, fmt='', cmap='Blues', 
                        xticklabels=["Negative", "Positive"], yticklabels=["Negative", "Positive"], ax=axes[idx])
            axes[idx].set_title(f"{run_name}", fontsize=10)
            axes[idx].set_xlabel('Predicted')
            axes[idx].set_ylabel('Actual')
        
        plt.tight_layout(rect=[0, 0, 1, 0.95]) 
        plt.show()
        
        # Display metrics table
        df_metrics = pd.DataFrame(metrics_data)
        try:
            from IPython.display import display
            display(df_metrics)
        except ImportError:
            print(df_metrics)  # Print if not in Jupyter


    # Use the new ''compute_confusion_matrices_multiple'' method
    def compute_confusion_matrices(self, evaluators: List[Evaluator], category: str):
        return self.compute_confusion_matrices_multiple({'#0': evaluators}, category = category, model_name='')

    def show_prompt(self, experiment_id):
        with LLMExperimentDatabase() as db:
            experiment = db.show_experiment(id=experiment_id)
            print(f"Experiment ID: {experiment.experiment_id}")
            print(f"System prompt: \n{experiment.system_prompt}\n")

    def fetch_experiment_data(self, experiment_id):
        """Fetches experiment details, results, and datasets from the database."""
        with LLMExperimentDatabase() as db:
            experiment = db.show_experiment(id=experiment_id)
            results = db.get_results_for_experiment(experiment_id)
            datasets = db.get_unique_datasets_for_experiment(experiment_id)
        return experiment, results, datasets

    def print_experiment_info(self, experiment, results):
        """Prints experiment metadata and result statistics."""
        if experiment.status != ExperimentStatus.COMPLETE.value:
            print(f"Experiment was not completed successfully: status {experiment.status}")
        

        print(f"Experiment on LLM '{experiment.model_name}' with temperature: '{experiment.temperature}' on {experiment.created_at}")
        print(f"Total files: {len(results)}")

        failures = sum(1 for result in results if result.error is not None)
        empty_results = sum(1 for result in results if result.llm_output == '')

        if failures > 0:
            print(f"There were '{failures}' failures")
        if empty_results > 0:
            print(f"There were '{empty_results}' empty results")

        if (failures > 0) or (empty_results > 0):
            print(f"Remaining candidate set: '{len(results) - failures - empty_results}'")


    def process_experiment_results(self, experiment, evaluating, results, categories: list[str]):
        """Processes experiment results and returns evaluator results."""
        if supports_structured_output(experiment.model_name):   
            return [self.structured_output_evaluation(result, evaluating, categories) for result in results]
        else:
            raise NotImplementedError()
            # return [self.parse_output(result) for result in results if self.parse_output(result) is not None]
    
    def validate_category(self, existing_category, new_category):
        """Validates that categories are consistent across experiments."""
        if existing_category and set(existing_category) != set(new_category):
            raise ValueError("Categories differ between experiments, evaluate them separately")
        return new_category
    
    def process_categories(self, categories):
        """Processes categories to always return a list (handles single & multiple categories)."""
        return [cat.strip() for cat in categories.split(",")]

    def validate_model_name(self, existing_model_name, new_model_name):
        """Validates that all experiments use the same LLM model."""
        if existing_model_name and existing_model_name != new_model_name:
            raise ValueError("LLM models differ between experiments, evaluate them separately")
        return new_model_name

