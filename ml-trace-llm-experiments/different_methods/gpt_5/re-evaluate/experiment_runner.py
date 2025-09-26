# experiment_runner.py
import os
import glob
import json
import traceback
from datetime import datetime
from typing import List, Dict, Any
from llm_feedback_critic import LLMFeedbackCritic
import pandas as pd
from llm_runner import LLMEvaluator
from golden_data_db import DataSet, GoldenDatasetDatabase
import sys

sys.path.append('/home/mtala/mtala_nfs/ml-trace-llm-experiments')

from experiment_db import LLMExperimentDatabase, ExperimentStatus, ExperimentBuilder
from experiment_utils import RiskCategory  # Claude-only
import metrics
import re

GOLDEN_LABEL_PATH = "/home/mtala/mtala_nfs/ml-trace-llm-experiments/results/golden_labels.csv"
RESULTS_PATH = "/home/mtala/mtala_nfs/ml-trace-llm-experiments/different_methods/gpt_5/re-evaluate/results"
_ANON_PREFIX_RE = re.compile(r'^ANONYMIZED_[^/]*')


def _deanon(p: str) -> str:
    p = (p or '').strip()
    # remove anonymized prefix if present (e.g., ANONYMIZED_IP_ADDRESS_0uber_score.py → uber_score.py)
    return _ANON_PREFIX_RE.sub('', p)

def _load_gold_paths(golden_path: str) -> set:
    df = pd.read_csv(golden_path)
    df.columns = df.columns.str.strip().str.lower()
    # de-anonymize golden paths so basename matching works (gad.py, uber_score.py, etc.)
    s = df["file_path"].astype(str).str.strip().map(_deanon)
    return set(s.tolist())


def _unwrap_eval_info(info: Any, identifier: str) -> Dict[str, Any]:
    """
    Normaliza el resultado (Pydantic, dict o JSON string) a un dict plano:
    {file_path, evaluation, category, reason, score}
    """
    payload: Dict[str, Any] = {}

    if info is None:
        return payload

    # Pydantic model
    if hasattr(info, "model_dump"):
        try:
            payload = info.model_dump()
        except Exception:
            payload = {}
    elif hasattr(info, "model_dump_json"):
        try:
            payload = json.loads(info.model_dump_json())
        except Exception:
            payload = {}
    # dict-like
    elif isinstance(info, dict):
        payload = dict(info)
    # JSON string
    elif isinstance(info, str):
        try:
            payload = json.loads(info)
        except Exception:
            payload = {}

    # Normaliza claves y añade file_path si falta
    keymap = {
        "File": "file_path",
        "File Path": "file_path",
        "file": "file_path",
        "Decision": "evaluation",
        "Evaluation": "evaluation",
        "Category": "category",
        "Reason": "reason",
        "Score": "score",
    }

    norm: Dict[str, Any] = {}
    for k, v in payload.items():
        kk = keymap.get(k, k)
        if isinstance(kk, str):
            kk = kk.strip().lower().replace(" ", "_")
        norm[kk] = v

    if not norm.get("file_path"):
        norm["file_path"] = identifier

    # Limpia reason
    if isinstance(norm.get("reason"), str):
        norm["reason"] = norm["reason"].replace("\n", " ").replace("\r", " ").strip()

    # Coerce score ("7/10", "Score: 7" → 7)
    if isinstance(norm.get("score"), str):
        import re
        m = re.search(r"\d+", norm["score"])
        if m:
            try:
                norm["score"] = int(m.group())
            except Exception:
                pass

    return {
        "file_path": norm.get("file_path", identifier),
        "evaluation": norm.get("evaluation", ""),
        "category": norm.get("category", ""),
        "reason": norm.get("reason", ""),
        "score": norm.get("score", ""),
        # campos extra si existen
        "evaluation_assessment": norm.get("evaluation_assessment", ""),
        "evaluation_prev_llm": norm.get("evaluation_prev_llm", ""),
    }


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
        print("Exp Runner Claude-only")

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
        #return dict(list(data.items())[:10])
        return data

    def load_gold_file_paths(self, golden_path: str) -> set:
        return _load_gold_paths(golden_path)

    def _latest_first_llm_csv(self) -> str:
        files = glob.glob(f"{RESULTS_PATH}/eval_*.csv")
        if not files:
            raise FileNotFoundError("No previous first LLM result files found.")
        return max(files, key=os.path.getctime)

    # ----------------------------- saves ---------------------------------

    def save_results_to_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        rows = []
        gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)
        gold_basenames = {os.path.basename(p) for p in gold_paths}

        for file_path, result in results.items():
            #if (file_path not in gold_paths) and (os.path.basename(file_path) not in gold_basenames):
            #    continue
            info = getattr(result, "evaluation", None)
            if not info:
                continue

            norm = _unwrap_eval_info(info, file_path)
            rows.append([
                file_path,
                str(norm.get("evaluation", "")),
                str(norm.get("category", "")),
                str(norm.get("reason", "")),
                str(norm.get("score", "")),
            ])

        df = pd.DataFrame(rows, columns=["file_path", "evaluation", "category", "reason", "score"])
        out = f"{RESULTS_PATH}/eval_{ts}.csv"
        df.to_csv(out, index=False)
        print(f"✅ First LLM results saved to: {out}")

    # Diff between LLM Comparator and evaluator (evaluating=True path)
    def save_comparison_results_to_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        rows = []
        gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)
        gold_basenames = {os.path.basename(p) for p in gold_paths}

        for file_path, result in results.items():
            #if (file_path not in gold_paths) and (os.path.basename(file_path) not in gold_basenames):
            #    continue
            info = getattr(result, "evaluation", None)
            if not info:
                continue

            norm = _unwrap_eval_info(info, file_path)
            rows.append([
                file_path,
                str(norm.get("evaluation_assessment", "")),
                str(norm.get("evaluation_prev_llm", "")),
                str(norm.get("category", "")),
                str(norm.get("reason", "")),
                str(norm.get("score", "")),
            ])

        df = pd.DataFrame(
            rows,
            columns=["file_path", "Evaluation assessment", "Evaluation previous LLM", "Category", "Reason", "Score"],
        )
        out = f"{RESULTS_PATH}/diff_{ts}.csv"
        df.to_csv(out, index=False, escapechar="\\", quoting=1)
        print(f"✅ Comparison (evaluating) results saved to: {out}")

    # When there is a comparator + 2 evaluations
    def save_comparator_results_to_csv(self, results):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        rows = []
        gold_paths = self.load_gold_file_paths(GOLDEN_LABEL_PATH)
        gold_basenames = {os.path.basename(p) for p in gold_paths}

        for file_path, result in results.items():
            #if (file_path not in gold_paths) and (os.path.basename(file_path) not in gold_basenames):
            #    continue

            info = getattr(result, "evaluation", None)
            if not info:
                continue

            norm = _unwrap_eval_info(info, file_path)
            rows.append([
                file_path,
                str(norm.get("evaluation", "")),
                str(norm.get("category", "")),
                str(norm.get("reason", "")),
                str(norm.get("score", "")),
            ])

        df = pd.DataFrame(rows, columns=["file_path", "evaluation", "category", "reason", "score"])
        out = f"{RESULTS_PATH}/comparator_{ts}.csv"
        df.to_csv(out, index=False, escapechar="\\", quoting=1)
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


            gold_basename_map = {}
            for gp in gold_paths:
                bn = os.path.basename(gp)
                gold_basename_map.setdefault(bn, set()).add(gp)

            filtered = {}
            kept_exact = kept_basename = 0
            ambiguous = []

            for fp, code in code_to_evaluate.items():
                if fp in gold_paths:
                    filtered[fp] = code
                    kept_exact += 1
                else:
                    bn = os.path.basename(fp)
                    matches = gold_basename_map.get(bn, set())
                    if len(matches) == 1:
                        filtered[fp] = code
                        kept_basename += 1
                    elif len(matches) > 1:
                        ambiguous.append(fp)  # skip ambiguous basenames

            code_to_evaluate = filtered
            kept_count = len(code_to_evaluate)
            skipped_count = loaded_count - kept_count
            print(f"[Filter] Gold: {len(gold_paths)} | Loaded: {loaded_count} | Kept exact: {kept_exact} | Kept basename: {kept_basename} | Ambiguous skipped: {len(ambiguous)} | Skipped: {skipped_count}")

            if kept_count == 0:
                raise ValueError("After filtering by golden labels, there are no files to evaluate. Check GOLDEN_LABEL_PATH and paths.")


            print(f"code to evaluate {code_to_evaluate}")
            experiment_id = db.upsert_experiment(experiment)
            experiment.set_experiment_id(experiment_id)
            print(f"Created experiment {experiment_id}")

            # Claude-only: nunca usamos structured_output de LangChain
            structured_output = False

            latest_file_df = None

            try:
                if self.evaluating:
                    latest = self._latest_first_llm_csv()
                    latest_file_df = pd.read_csv(latest)
                    print(f"FIRST LLM FILE BEING USED: {latest}")

                    evaluator = LLMEvaluator(
                        model=self.model_name,
                        system_prompt=self.system_prompt,
                        structured_output=structured_output,  # False
                        times=self.times,
                        second_llm_output=latest_file_df,
                    )
                    final_results = evaluator.execute(code_to_evaluate=code_to_evaluate)
                    self.save_comparison_results_to_csv(final_results)
                    evaluation_results = final_results

                else:
                    # === New: two-stage loop with feedback critic ===
                    max_rounds = 2
                    critic = LLMFeedbackCritic(model=self.model_name)  # same model, or choose another if you like

                    # We will run per-file sequentially to respect the feedback loop per item,
                    # but still keep per-file parallel if you later want; here we keep it simple & safe.
                    final_results: Dict[str, ProcessingResult] = {}
                    trace_rows = []  # optional: to save feedback loop trace

                    # Iterate each file_path deterministically
                    for file_path, code in code_to_evaluate.items():
                        current_feedback = ""
                        last_result: Optional[ProcessingResult] = None
                        rounds = 0

                        while rounds < max_rounds:
                            rounds += 1
                            # 1) run evaluator once for this file with current feedback
                            per_file_dict = {file_path: code}
                            per_file_feedback = {file_path: current_feedback} if current_feedback else {}
                            evaluator = LLMEvaluator(
                                model=self.model_name,
                                system_prompt=self.system_prompt,
                                structured_output=False,
                                times=self.times,
                            )
                            result_map = evaluator.execute(code_to_evaluate=per_file_dict, feedback_per_file=per_file_feedback)
                            result = result_map[file_path]
                            last_result = result

                            # unwrap normalized payload for the critic
                            norm = _unwrap_eval_info(getattr(result, "evaluation", None), file_path)

                            # 2) critic judges the evaluator output
                            critic_judgement = critic.judge(
                                system_prompt_for_eval=self.system_prompt,
                                code=code,
                                evaluator_json=norm,
                            )
                            verdict = critic_judgement.get("verdict", "NOT_GOOD_ENOUGH")
                            feedback = critic_judgement.get("feedback", "")

                            # Keep a trace row (optional)
                            trace_rows.append([
                                file_path, rounds, verdict, feedback,
                                str(norm.get("evaluation", "")),
                                str(norm.get("category", "")),
                                str(norm.get("reason", "")),
                                str(norm.get("score", "")),
                            ])

                            print(f"[Critic] {file_path} | round {rounds} | verdict={verdict} | feedback={feedback[:200]}")

                            if verdict == "SATISFACTORY":
                                break
                            else:
                                current_feedback = feedback  # feed it back and loop

                        # Store the last evaluator result (either satisfactory or after max rounds)
                        final_results[file_path] = last_result

                    # Save final results using your existing function
                    self.save_results_to_csv(final_results)

                    # Optional: save the feedback loop trace
                    try:
                        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                        df_trace = pd.DataFrame(
                            trace_rows,
                            columns=["file_path","round","verdict","feedback","evaluation","category","reason","score"]
                        )
                        out_trace = f"{RESULTS_PATH}/trace_{ts}.csv"
                        df_trace.to_csv(out_trace, index=False, escapechar="\\", quoting=1)
                        print(f"📝 Feedback trace saved to: {out_trace}")
                    except Exception as e:
                        print(f"[WARN] Could not save feedback trace: {e}")

                    evaluation_results = final_results
            

                # persist results in DB
                for key, value in evaluation_results.items():
                    code_identifier = key
                    llm_output = ""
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
                        latency_ms=value.latency * 100,  # mantén como estaba
                        token_count_prompt=value.prompt_tokens,
                        token_count_output=value.completion_tokens,
                    )

                experiment.set_status(ExperimentStatus.COMPLETE)
                if self.evaluating and latest_file_df is None:
                    raise ValueError("Expected previous evaluation file but none was found.")
                if not self.evaluating and latest_file_df is not None:
                    raise ValueError("First evaluation should not have a previous output file loaded.")

            except Exception:
                print(f"Failed: with {traceback.format_exc()}")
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
