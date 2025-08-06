import pandas as pd
import numpy as np
import glob
import os
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix

def load_latest_file(pattern):
    files = glob.glob(pattern)
    if not files:
        raise FileNotFoundError(f"No files found for pattern: {pattern}")
    return max(files, key=os.path.getctime)

def load_golden_labels(golden_path):
    df = pd.read_csv(golden_path)
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns={"evaluation": "gold_label"})
    return df

def get_llm1_predictions(path):
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns={"evaluation": "prediction"})
    return df

def interpret_llm2_predictions(row):
    if row["evaluation assessment"] == "CORRECT":
        return row["evaluation previous llm"]
    elif row["evaluation assessment"] == "INCORRECT":
        prev = row["evaluation previous llm"]
        if prev == "DECISION_APPLICABLE":
            return "DECISION_NOT_APPLICABLE"
        elif prev == "DECISION_NOT_APPLICABLE":
            return "DECISION_APPLICABLE"
    return None

def get_llm2_predictions(path):
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()
    df["prediction"] = df.apply(interpret_llm2_predictions, axis=1)
    return df

def compute_metrics(y_true, y_pred, label_map):
    y_true_bin = np.array([label_map.get(x, -1) for x in y_true])
    y_pred_bin = np.array([label_map.get(x, -1) for x in y_pred])

    valid = (y_true_bin >= 0) & (y_pred_bin >= 0)
    y_true_bin = y_true_bin[valid]
    y_pred_bin = y_pred_bin[valid]

    cm = confusion_matrix(y_true_bin, y_pred_bin)
    precision = precision_score(y_true_bin, y_pred_bin, zero_division=0)
    recall = recall_score(y_true_bin, y_pred_bin, zero_division=0)
    f1 = f1_score(y_true_bin, y_pred_bin, zero_division=0)
    fpr = cm[0,1] / (cm[0,1] + cm[0,0]) if (cm[0,1] + cm[0,0]) > 0 else 0

    return {
        "Precision": precision,
        "Recall": recall,
        "F1-score": f1,
        "False Positive Rate": fpr
    }

def print_comparison(m1, m2):
    print("\n📊 Metric Comparison:\n")
    print(f"{'Metric':<25}{'LLM1':>10}{'LLM2':>10}{'Δ (LLM2 - LLM1)':>20}")
    for k in m1.keys():
        delta = m2[k] - m1[k]
        print(f"{k:<25}{m1[k]:>10.3f}{m2[k]:>10.3f}{delta:>20.3f}")
