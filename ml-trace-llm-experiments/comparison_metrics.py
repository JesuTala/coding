

import pandas as pd
from metrics_jesu import Metrics
from statistics import mean, median, stdev
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix

def _norm_label(x: str) -> str:
    if x is None:
        return ""
    x = str(x).strip().upper().replace(" ", "_")
    if x in {"APPLICABLE", "DECISION_APPLICABLE"}: return "DECISION_APPLICABLE"
    if x in {"NOT_APPLICABLE", "DECISION_NOT_APPLICABLE"}: return "DECISION_NOT_APPLICABLE"
    return x

def evaluate_and_summarize_group(group_name: str, experiment_ids: list[int], evaluating: bool = False):
    print(f"\n📊 Evaluating group {group_name} with {len(experiment_ids)} experiments...")

    metrics = Metrics()
    collected = {"Precision": [], "Recall": [], "F1 Score": [], "False Positive Rate": []}

    total_experiments = empty_eval_results = no_filtered_evaluators = insufficient_labels = 0

    for eid in experiment_ids:
        total_experiments += 1
        print(f"\n➡️ Evaluating experiment ID: {eid}")
        try:
            evaluators_dict = metrics.evaluate_all(
                [eid],
                evaluating=evaluating,               # 👈 KEY FIX
                show_differences=False,
                breakdown_datasets=False
            )
        except KeyError as e:
            print(f"❌ KeyError in experiment {eid}: {e}")
            continue

        if not evaluators_dict:
            print(f"⚠️ No evaluators returned for experiment {eid}")
            empty_eval_results += 1
            continue

        group = list(evaluators_dict.values())[0]
        filtered = [e for e in group if e and _norm_label(getattr(e, "golden_data_flag", "")) != "NOT_SURE"]

        all_golden_labels = set(_norm_label(getattr(e, "golden_data_flag", "")) for e in group if e)
        all_eval_labels   = set(_norm_label(getattr(e, "evaluation", ""))       for e in group if e)
        print(f"  🏷️  Unique golden_data_flag labels: {all_golden_labels}")
        print(f"  🧪 Unique evaluation labels: {all_eval_labels}")
        print(f"  🔍 Filtered evaluators: {len(filtered)}")

        if not filtered:
            print(f"  ⚠️ No evaluators after filtering for experiment {eid}")
            no_filtered_evaluators += 1
            continue

        label_map = {"DECISION_APPLICABLE": 1, "DECISION_NOT_APPLICABLE": 0}
        try:
            y_true = [label_map[_norm_label(e.golden_data_flag)] for e in filtered]
            y_pred = [label_map[_norm_label(e.evaluation)]       for e in filtered]
        except KeyError as e:
            print(f"  ⚠️ Found an unmapped label: {e}")
            continue

        if len(y_true) == 0 or len(y_pred) == 0:
            print(f"  ⚠️ No samples for experiment {eid}")
            insufficient_labels += 1
            continue

        # Force 2x2 even if a class is missing
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        p = precision_score(y_true, y_pred, zero_division=0)
        r = recall_score(y_true, y_pred,   zero_division=0)
        f = f1_score(y_true, y_pred,       zero_division=0)
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

        # Keep zeros — they are valid and informative
        collected["Precision"].append(p)
        collected["Recall"].append(r)
        collected["F1 Score"].append(f)
        collected["False Positive Rate"].append(fpr)

    # Summary
    rows = []
    for metric, values in collected.items():
        rows.append({
            "Metric": metric,
            **({ "Mean": round(mean(values), 4), "Median": round(median(values), 4),
                 "Min": round(min(values), 4), "Max": round(max(values), 4),
                 "Std": round(stdev(values), 4) if len(values) > 1 else 0.0 }
               if values else
               { "Mean": "—", "Median": "—", "Min": "—", "Max": "—", "Std": "—" })
        })

    df_summary = pd.DataFrame(rows)
    print(f"\n📋 Resumen de métricas para {group_name}:")
    print(df_summary.to_markdown(index=False))

    print(f"\n🛑 Summary for {group_name}:")
    print(f"  Total experiments evaluated: {total_experiments}")
    print(f"  Experiments with no evaluators: {empty_eval_results}")
    print(f"  Experiments with no filtered evaluators: {no_filtered_evaluators}")
    print(f"  Experiments with no samples / missing labels: {insufficient_labels}")

def run_aggregated_summary_from_file(file_path: str):
    df = pd.read_csv(file_path)

    def _col_to_ids(col):
        return df[col].dropna().astype(int).tolist() if col in df.columns else []

    exp1_ids       = _col_to_ids('exp_id_1')
    exp2_ids       = _col_to_ids('exp_id_2')
    comparator_ids = _col_to_ids('comparator_id')

    print(f"Loaded IDs → exp1: {len(exp1_ids)}, exp2: {len(exp2_ids)}, comparator: {len(comparator_ids)}")

    # All three were launched with evaluating=False in your runner
    evaluate_and_summarize_group("exp_id_1", exp1_ids, evaluating=False)
    evaluate_and_summarize_group("exp_id_2", exp2_ids, evaluating=False)
    evaluate_and_summarize_group("comparator_id", comparator_ids, evaluating=False)

"""
def evaluate_and_summarize_group(group_name: str, experiment_ids: list[int]):
    print(f"\n📊 Evaluando grupo {group_name} con {len(experiment_ids)} experimentos...")

    metrics = Metrics()

    collected = {
        "Precision": [],
        "Recall": [],
        "F1 Score": [],
        "False Positive Rate": []
    }

    total_experiments = 0
    empty_eval_results = 0
    no_filtered_evaluators = 0
    not_enough_unique_labels = 0
    zero_valued_metrics = 0

    for eid in experiment_ids:
        total_experiments += 1
        print(f"\n➡️ Evaluating experiment ID: {eid}")
        try:
            evaluators_dict = metrics.evaluate_all([eid], show_differences=False, breakdown_datasets=False)
        except KeyError as e:
            print(f"❌ KeyError in experiment {eid}: {e}")
            continue
        
        if not evaluators_dict:
            print(f"⚠️  No evaluators returned for experiment {eid}")
            empty_eval_results += 1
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
            no_filtered_evaluators += 1
            continue

        label_map = {"DECISION_APPLICABLE": 1, "DECISION_NOT_APPLICABLE": 0, "APPLICABLE": 1, "NOT_APPLICABLE": 0}

        try:
            y_true = [label_map[e.golden_data_flag] for e in filtered]
            y_pred = [label_map[e.evaluation] for e in filtered]
        except KeyError as e:
            print(f"  ⚠️  Found an unmapped label: {e}")
            continue

        if len(set(y_true)) < 2 or len(set(y_pred)) < 2:
            print(f"  ⚠️  Not enough unique labels for experiment {eid}")
            not_enough_unique_labels += 1
            continue

        p = precision_score(y_true, y_pred, zero_division=0)
        r = recall_score(y_true, y_pred, zero_division=0)
        f = f1_score(y_true, y_pred, zero_division=0)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0

        if any(val == 0.0 for val in [p, r, f, fpr]):
            print(f"  ⚠️  Skipping experiment {eid} due to zero-valued metric(s)")
            zero_valued_metrics += 1
            continue

        collected["Precision"].append(p)
        collected["Recall"].append(r)
        collected["F1 Score"].append(f)
        collected["False Positive Rate"].append(fpr)

    # Summary of metrics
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

    # Print error summary
    print(f"\n🛑 Summary of excluded experiments for {group_name}:")
    print(f"  Total experiments evaluated: {total_experiments}")
    print(f"  Experiments with no evaluators: {empty_eval_results}")
    print(f"  Experiments with no filtered evaluators: {no_filtered_evaluators}")
    print(f"  Experiments with insufficient unique labels: {not_enough_unique_labels}")
    print(f"  Experiments skipped due to zero-valued metrics: {zero_valued_metrics}")

def run_aggregated_summary_from_file(file_path: str):
    df = pd.read_csv(file_path)

    exp1_ids = df['exp_id_1'].dropna().astype(int).tolist()
    exp2_ids = df['exp_id_2'].dropna().astype(int).tolist()
    comparator_ids = df['comparator_id'].dropna().astype(int).tolist()

    evaluate_and_summarize_group("exp_id_1", exp1_ids)
    evaluate_and_summarize_group("exp_id_2", exp2_ids)
    evaluate_and_summarize_group("comparator_id", comparator_ids)
    """