import pandas as pd
from metrics_jesu import Metrics
from statistics import mean, median, stdev
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix

def evaluate_and_summarize_group(group_name: str, experiment_ids: list[int]):
    print(f"\n📊 Evaluando grupo {group_name} con {len(experiment_ids)} experimentos...")

    metrics = Metrics()

    collected = {
        "Precision": [],
        "Recall": [],
        "F1 Score": [],
        "False Positive Rate": []
    }

    for eid in experiment_ids:
        print(f"\n➡️ Evaluating experiment ID: {eid}")
        try:
            evaluators_dict = metrics.evaluate_all([eid], show_differences=False, breakdown_datasets=False)
        except KeyError as e:
            print(f"❌ KeyError in experiment {eid}: {e}")
            continue
        
        if not evaluators_dict:
            print(f"⚠️  No evaluators returned for experiment {eid}")
            continue

        group = list(evaluators_dict.values())[0]
        filtered = [e for e in group if e and e.golden_data_flag != 'NOT_SURE']

        all_golden_labels = set(e.golden_data_flag for e in group if e)
        all_eval_labels = set(e.evaluation for e in group if e)


        print(f"  🏷️  Unique golden_data_flag labels: {all_golden_labels}")
        print(f"  🧪 Unique evaluation labels: {all_eval_labels}")
        print(f"  🔍 Filtered evaluators: {len(filtered)}")

        if not filtered:
            print(f"  ⚠️  No evaluators after filtering for experiment {eid}")
            continue

        label_map = {"DECISION_APPLICABLE": 1, "DECISION_NOT_APPLICABLE": 0, "APPLICABLE": 1, "NOT_APPLICABLE": 0}
        y_true = [label_map[e.golden_data_flag] for e in filtered]
        y_pred = [label_map[e.evaluation] for e in filtered]

        if len(set(y_true)) < 2 or len(set(y_pred)) < 2:
            print(f"  ⚠️  Not enough unique labels for experiment {eid}")
            continue

        p = precision_score(y_true, y_pred, zero_division=0)
        r = recall_score(y_true, y_pred, zero_division=0)
        f = f1_score(y_true, y_pred, zero_division=0)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0
        
        if any(val == 0.0 for val in [p, r, f, fpr]):
            print(f"  ⚠️  Skipping experiment {eid} due to zero-valued metric(s)")
            continue

        collected["Precision"].append(p)
        collected["Recall"].append(r)
        collected["F1 Score"].append(f)
        collected["False Positive Rate"].append(fpr)

    # Convert to DataFrame
    rows = []
    for metric, values in collected.items():
        if values:
            row = {
                "Metric": metric,
                "Mean": round(mean(values), 4),
                "Median": round(median(values), 4),
                "Min": round(min(values), 4),
                "Max": round(max(values), 4),
                "Std": round(stdev(values), 4) if len(values) > 1 else 0.0
            }
        else:
            row = {
                "Metric": metric,
                "Mean": "—",
                "Median": "—",
                "Min": "—",
                "Max": "—",
                "Std": "—"
            }
        rows.append(row)

    df_summary = pd.DataFrame(rows)
    print(f"\n📋 Resumen de métricas para {group_name}:")
    print(df_summary.to_markdown(index=False))


def run_aggregated_summary_from_file(file_path: str):
    df = pd.read_csv(file_path)

    exp1_ids = df['exp_id_1'].dropna().astype(int).tolist()
    exp2_ids = df['exp_id_2'].dropna().astype(int).tolist()
    comparator_ids = df['comparator_id'].dropna().astype(int).tolist()

    evaluate_and_summarize_group("exp_id_1", exp1_ids)
    evaluate_and_summarize_group("exp_id_2", exp2_ids)
    evaluate_and_summarize_group("comparator_id", comparator_ids)