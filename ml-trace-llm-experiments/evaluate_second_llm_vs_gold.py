import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score

def load_data(gold_path, llm2_path):
    gold_df = pd.read_csv(gold_path)
    llm2_df = pd.read_csv(llm2_path)

    # Normalizamos columnas
    gold_df.columns = gold_df.columns.str.strip().str.lower()
    llm2_df.columns = llm2_df.columns.str.strip().str.lower()

    return gold_df, llm2_df


def interpret_llm2_decision(row):
    if row["evaluation assessment"] == "CORRECT":
        return row["evaluation previous llm"]
    elif row["evaluation assessment"] == "INCORRECT":
        prev = row["evaluation previous llm"]
        if prev == "DECISION_APPLICABLE":
            return "DECISION_NOT_APPLICABLE"
        elif prev == "DECISION_NOT_APPLICABLE":
            return "DECISION_APPLICABLE"
    return None


def compute_metrics(y_true, y_pred, label_map, title="Second LLM Evaluation"):
    # Map string labels to 0/1
    y_true_bin = np.array([label_map.get(label, -1) for label in y_true])
    y_pred_bin = np.array([label_map.get(label, -1) for label in y_pred])

    # Filter out invalid rows
    valid = (y_true_bin >= 0) & (y_pred_bin >= 0)
    y_true_bin = y_true_bin[valid]
    y_pred_bin = y_pred_bin[valid]

    cm = confusion_matrix(y_true_bin, y_pred_bin)
    precision = precision_score(y_true_bin, y_pred_bin, zero_division=0)
    recall = recall_score(y_true_bin, y_pred_bin, zero_division=0)
    f1 = f1_score(y_true_bin, y_pred_bin, zero_division=0)
    fpr = cm[0,1] / (cm[0,1] + cm[0,0]) if (cm[0,1] + cm[0,0]) > 0 else 0

    # Heatmap
    formatted_cm = np.array([["TN\n{}".format(cm[0,0]), "FP\n{}".format(cm[0,1])],
                             ["FN\n{}".format(cm[1,0]), "TP\n{}".format(cm[1,1])]])

    sns.heatmap(cm, annot=formatted_cm, fmt='', cmap='Blues',
                xticklabels=["Negative", "Positive"],
                yticklabels=["Negative", "Positive"])
    plt.title(title)
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.tight_layout()
    plt.show()

    print("Precision:", precision)
    print("Recall:", recall)
    print("F1-score:", f1)
    print("False Positive Rate:", fpr)


def evaluate(llm2_path, golden_path):
    gold_df, llm2_df = load_data(golden_path, llm2_path)

    # Interpretar la predicción final
    llm2_df["final_prediction"] = llm2_df.apply(interpret_llm2_decision, axis=1)

    merged = pd.merge(gold_df, llm2_df, on="file_path", how="inner")

    label_map = {
        "APPLICABLE": 1,
        "NOT_APPLICABLE": 0,
        "DECISION_APPLICABLE": 1,
        "DECISION_NOT_APPLICABLE": 0
    }

    gold_df = gold_df.rename(columns={"evaluation": "gold_label"})

    merged = pd.merge(gold_df, llm2_df, on="file_path", how="inner")

    compute_metrics(
        y_true=merged["gold_label"],
        y_pred=merged["final_prediction"],
        label_map=label_map,
        title="Second LLM Confusion Matrix vs Golden Labels"
    )