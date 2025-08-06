import pandas as pd
from golden_data_db import GoldenDatasetDatabase, RiskClassification, DataSet
from experiment_utils import RiskCategory
from typing import List

def get_applicable_gold_labels(datasets: List[DataSet], categories: List[RiskCategory]):
    output = []

    with GoldenDatasetDatabase() as db:
        data = db.get_cleaned_data(datasets)
        for file_path in data.keys():
            gold_eval = db.get_risk_evaluations(file_path, [cat.value for cat in categories])
            
            if RiskClassification.APPLICABLE.value in gold_eval.values():
                final = RiskClassification.APPLICABLE.value
            elif RiskClassification.NOT_SURE.value in gold_eval.values():
                final = RiskClassification.NOT_SURE.value
            else:
                final = RiskClassification.NOT_APPLICABLE.value

            matched_category = next((cat for cat, label in gold_eval.items() if label == final), None)
            if "NOT_SURE" in (file_path, final, matched_category):
                continue
            
            output.append([file_path, final, matched_category])

    return output


def save_to_csv(rows: List[list], filename: str):
    df = pd.DataFrame(rows, columns=["file_path", "evaluation", "category"])
    df.to_csv(filename, index=False)
    print(f"CSV saved to {filename}")

