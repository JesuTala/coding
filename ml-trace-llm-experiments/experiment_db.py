import sqlite3
import enum
import os
import traceback
from typing import Optional, List
from experiment_utils import RiskCategory

class ExperimentStatus(enum.Enum):
    RUNNING = "RUNNING"
    COMPLETE = "COMPLETE"
    RUN_FAILURE = "RUN_FAILURE"

script_dir = os.path.dirname(os.path.abspath(__file__))

class Results:
    def __init__(self, id=None, experiment_id=None, code_identifier=None, input_text=None, llm_output=None,
                 latency_ms=None, token_count_prompt=None, token_count_output=None, error=None):
        self.id = id
        self.experiment_id = experiment_id
        self.code_identifier = code_identifier
        self.input_text = input_text
        self.llm_output = llm_output
        self.latency_ms = latency_ms
        self.token_count_prompt = token_count_prompt
        self.token_count_output = token_count_output
        self.error = error

    def __repr__(self):
        return (f"Results(id={self.id}, experiment_id={self.experiment_id}, code_identifier={self.code_identifier}, "
                f"input_text={self.input_text}, llm_output={self.llm_output}, latency_ms={self.latency_ms}, "
                f"token_count_prompt={self.token_count_prompt}, token_count_output={self.token_count_output}, "
                f"error={self.error})")

class ResultsBuilder:
    def __init__(self):
        self._result = Results()

    def set_id(self, id):
        self._result.id = id
        return self

    def set_experiment_id(self, experiment_id):
        self._result.experiment_id = experiment_id
        return self

    def set_code_identifier(self, code_identifier):
        self._result.code_identifier = code_identifier
        return self

    def set_input_text(self, input_text):
        self._result.input_text = input_text
        return self

    def set_llm_output(self, llm_output):
        self._result.llm_output = llm_output
        return self

    def set_latency_ms(self, latency_ms):
        self._result.latency_ms = latency_ms
        return self

    def set_token_count_prompt(self, token_count_prompt):
        self._result.token_count_prompt = token_count_prompt
        return self

    def set_token_count_output(self, token_count_output):
        self._result.token_count_output = token_count_output
        return self

    def set_error(self, error):
        self._result.error = error
        return self

    def build(self):
        return self._result

class ExperimentBuilder:
    """
    Builder Pattern for constructing/updating experiment records.
    """
    def __init__(self, categories: List[RiskCategory]):
        if not categories:
            raise ValueError('Categories cannot be empty')
        
        self.experiment_id: Optional[int] = None
        self.system_prompt: Optional[str] = None
        self.model_name: Optional[str] = None
        self.description: Optional[str] = None
        self.temperature: Optional[int] = None
        self.seed: Optional[int] = None
        self.latency_ms: Optional[int] = None
        self.status: Optional[ExperimentStatus] = None
        self.error: Optional[str] = None
        self.categories: List[RiskCategory] = categories
        self.created_at: Optional[str] = None  # for reading only


    def set_experiment_id(self, experiment_id: int):
        self.experiment_id = experiment_id
        return self
    
    def set_system_prompt(self, system_prompt: str):
        self.system_prompt = system_prompt
        return self

    def set_model_name(self, model_name: str):
        self.model_name = model_name
        return self

    def set_description(self, description: str):
        self.description = description
        return self

    def set_temperature(self, temperature: int):
        self.temperature = temperature
        return self

    def set_seed(self, seed: int):
        self.seed = seed
        return self

    def set_latency(self, latency_ms: int):
        self.latency_ms = latency_ms
        return self

    def set_status(self, status: ExperimentStatus):
        self.status = status
        return self

    def set_error(self, error: str):
        self.error = error
        return self

    def set_created_at(self, created_at: str):
        self.created_at = created_at
        return self

    def __str__(self):
        """String representation of the ExperimentBuilder instance."""
        return (
            f"Experiment ID: {self.experiment_id}\n"
            f"System Prompt: {self.system_prompt}\n"
            f"Model Name: {self.model_name}\n"
            f"Description: {self.description}\n"
            f"Temperature: {self.temperature}\n"
            f"Seed: {self.seed}\n"
            f"Latency (ms): {self.latency_ms}\n"
            f"Status: {self.status}\n"
            f"Error: {self.error}\n"
            f"Created At: {self.created_at}\n"
            f"Categories: {self.categories}\n"
        )
    
    def __repr__(self):
        return self.__str__()


class LLMExperimentDatabase:
    """
    Manages creation and interaction with:
      - experiment
      - results
    tables in SQLite.
    """

    def __init__(self):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.db_path = os.path.join(script_dir, "__data__/riskassessment.db")
        self._conn = None
        self._connect()

    def _connect(self):
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row

    def __enter__(self):
        """
        Enter the runtime context related to this object.
        Returns self so that it can be used as 'with LLMExperimentDatabase(...) as db:'
        """
        return self

    def init_tables(self):
        """
        Create the below tables if they do not exist:
          - experiment
          - results
        """
        with self._conn:
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS experiment (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    system_prompt TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    description TEXT,
                    categories TEXT NOT NULL,
                    temperature TEXT,
                    seed INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    latency_ms INTEGER,
                    status TEXT NOT NULL CHECK (
                               status IN ('RUN_FAILURE','COMPLETE', 'RUNNING')
                    ),
                    error TEXT,
                    UNIQUE(id)
                );
            """)
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    experiment_id INTEGER NOT NULL,
                    code_identifier TEXT NOT NULL,
                    input_text TEXT,
                    llm_output TEXT,
                    latency_ms INTEGER,
                    token_count_prompt INTEGER,
                    token_count_output INTEGER,
                    error TEXT,
                    FOREIGN KEY(experiment_id) REFERENCES experiment(id),
                    FOREIGN KEY(code_identifier) REFERENCES golden_data_set(unique_identifier)
                );
            """)


    def upsert_experiment(self, experiment: ExperimentBuilder) -> int:
        """
        Performs an UPSERT (INSERT or UPDATE) operation.
        If an experiment with the same (id) exists, it updates.
        Otherwise, it inserts a new record.
        """
        with self._conn:
            cur = self._conn.execute(
                """
                INSERT INTO experiment (id, system_prompt, model_name, description, 
                                        temperature, seed, latency_ms, status, error, categories)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id)
                DO UPDATE SET
                    status = excluded.status,
                    error = excluded.error
                RETURNING id;
                """,
                (
                    experiment.experiment_id,
                    experiment.system_prompt,
                    experiment.model_name,
                    experiment.description,
                    experiment.temperature,
                    experiment.seed,
                    experiment.latency_ms,
                    experiment.status.value,
                    experiment.error,
                    ",".join(category.value for category in experiment.categories)
                )
            )
            experiment_id = cur.fetchone()[0]
            return experiment_id
        

    def create_experiment(self, builder: ExperimentBuilder) -> int:
        """
        Inserts a new experiment row and returns the newly created experiment_id.
        """
        with self._conn:
            cur = self._conn.execute(
                """
                INSERT INTO experiment (system_prompt, model_name, description, temperature, seed, categories)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (builder.system_prompt, builder.model_name, builder.description, builder.temperature, builder.seed, 
                 ",".join(category.value for category in builder.categories))
            )
        return cur.lastrowid

    def add_result(self, experiment_id: int, code_identifier: str,
                   llm_output: str, latency_ms: int,
                   token_count_prompt: int = None, token_count_output: int = None, error: str = None, input_text: str = None):
        """
        Inserts a single result row tied to a specific experiment.
        """
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO results
                (experiment_id, code_identifier, input_text, llm_output,
                 latency_ms, token_count_prompt, token_count_output, error)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    experiment_id,
                    code_identifier,
                    input_text,
                    llm_output,
                    latency_ms,
                    token_count_prompt,
                    token_count_output,
                    error
                )
            )

    def get_results_for_experiment(self, experiment_id: int) -> List[Results]:
        """
        Fetch all results for a given experiment.
        """
        query = """
            SELECT * FROM results WHERE experiment_id = ?
        """
        with self._conn:
            cursor = self._conn.execute(query, (experiment_id,))
            rows = cursor.fetchall()
            return [
                (ResultsBuilder()
                    .set_id(row["id"])
                    .set_experiment_id(row["experiment_id"])
                    .set_code_identifier(row["code_identifier"])
                    .set_input_text(row["input_text"])
                    .set_llm_output(row["llm_output"])
                    .set_latency_ms(row["latency_ms"])
                    .set_token_count_prompt(row["token_count_prompt"])
                    .set_token_count_output(row["token_count_output"])
                    .set_error(row["error"])
                    .build()
                )
                for row in rows
            ]

    def show_experiments(self):
        """
        Fetch all experiments.
        """
        query = """
            SELECT * FROM experiment
        """
        cursor = self._conn.execute(query)
        return cursor.fetchall()

    def show_experiment(self, id: int):
        """
        Fetch all experiments.
        """
        query = """
            SELECT * FROM experiment where id = ?
        """
        with self._conn:
            cursor = self._conn.execute(query, (id,))
            row = cursor.fetchone()
            if row:
                return (
                    ExperimentBuilder(row["categories"])
                    .set_experiment_id(row["id"])
                    .set_system_prompt(row["system_prompt"])
                    .set_model_name(row["model_name"])
                    .set_description(row["description"])
                    .set_temperature(row["temperature"] if row["temperature"] is not None else None)
                    .set_seed(row["seed"])
                    .set_latency(row["latency_ms"])
                    .set_status(row["status"])
                    .set_error(row["error"])
                    .set_created_at(row["created_at"])
                )
            else:
                return None

    def get_unique_datasets_for_experiment(self, experiment_id):
        with self._conn:
            cur = self._conn.execute("""
                SELECT DISTINCT g.dataset
                FROM results r
                JOIN golden_data_set g ON r.code_identifier = g.unique_identifier
                WHERE r.experiment_id = ?;
                """,
                (experiment_id, )
            )

            return {row[0] for row in cur.fetchall()}

    def print_table(self, table_name: str):
        """
        Fetch all experiments.
        """
        query = f"""
            SELECT * from {table_name}
        """
        cursor = self._conn.execute(query)
        contents = cursor.fetchall()
        for entry in contents:
            print(dict(entry))
        print(f"Total rows in '{table_name}' table: {len(contents)}")

    def create_indexes(self):
        self._conn.execute(
            """CREATE INDEX IF NOT EXISTS idx_results_experiment_id ON results (experiment_id);"""
        )

    def delete_range(self, start_id: int, end_id: int):
        with self._conn:
            self._conn.execute("""
                DELETE FROM results
                WHERE experiment_id BETWEEN ? AND ?;
            """, (start_id, end_id))

            self._conn.execute("""
                DELETE FROM experiment
                WHERE id BETWEEN ? AND ?;
            """, (start_id, end_id))

    def clear_tables(self): 
        with self._conn:
            self._conn.execute("""DELETE FROM experiment;""")
            self._conn.execute("""DELETE FROM results;""")

    def vacuum(self): 
        with self._conn:
            self._conn.execute("""vacuum;""")

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
    
    def __exit__(self, exc_type, exc_value, tb):
        """
        Exit the runtime context and close the DB connection automatically.
        """
        self.close()
        if exc_type is not None:
            traceback.print_exception(exc_type, exc_value, tb)

if __name__ == "__main__":
    with LLMExperimentDatabase() as db:
        db.init_tables()
        db.create_indexes()
        # db.delete_range(0, 100)
        db.vacuum()
        # db.print_table('experiment')
        # db.print_table('results')