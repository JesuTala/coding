import os
import sqlite3
import csv
import enum
import traceback
import sys
import csv
from typing import Optional, List
import pandas as pd

class DataSet(enum.Enum):
    DSW = "DSW"
    UBER_CODE = "UBER_CODE"
    PUBLIC = "PUBLIC"

class RiskClassification(enum.Enum):
    APPLICABLE = "APPLICABLE"
    NOT_SURE = "NOT_SURE"
    NOT_APPLICABLE = "NOT_APPLICABLE"

script_dir = os.path.dirname(os.path.abspath(__file__))

class GoldenDataSetBuilder:
    """Builder for constructing a GoldenDataSet row."""
    
    def __init__(self, unique_identifier: str, dataset: DataSet, is_ai_generated: bool = False):
        self.unique_identifier = unique_identifier
        self.raw_code: str = None
        self.cleaned_code: str = None
        self.dataset: DataSet = dataset
        self.is_ai_generated: bool = is_ai_generated
        
        # Additional fields from the table schema
        self.subtle_manipulation_techniques: RiskClassification 
        self.exploiting_vulnerabilities: RiskClassification 
        self.biometric_categorization: RiskClassification 
        self.social_scoring: RiskClassification 
        self.criminal_offense_risk: RiskClassification 
        self.facial_recognition_database_compilation: RiskClassification 
        self.emotion_inference: RiskClassification 
        self.real_time_biometric_identification: RiskClassification 
        
        self.financial_loans_or_credit_decisions: RiskClassification 
        self.hiring_decisions_or_cv_filtering: RiskClassification
        self.facial_recognition_or_biometric_identity_verification: RiskClassification
        self.platform_access: RiskClassification 
        self.deactivation_decisions: RiskClassification 
        self.matching_based_on_driver_specific_features: RiskClassification 
        self.personalized_pricing: RiskClassification
        self.user_demographic_characteristics_inferences: RiskClassification
        

    def set_raw_code(self, raw_code: int):
        self.raw_code = raw_code
        return self
    
    def set_cleaned_code(self, cleaned_code: str):
        self.cleaned_code = cleaned_code
        return self

    def set_subtle_manipulation_techniques(self, value: RiskClassification):
        self.subtle_manipulation_techniques = value
        return self
    
    def set_exploiting_vulnerabilities(self, value: RiskClassification):
        self.exploiting_vulnerabilities = value
        return self
    
    def set_biometric_categorization(self, value: RiskClassification):
        self.biometric_categorization = value
        return self
    
    def set_social_scoring(self, value: RiskClassification):
        self.social_scoring = value
        return self
    
    def set_criminal_offense_risk(self, value: RiskClassification):
        self.criminal_offense_risk = value
        return self
    
    def set_facial_recognition_database_compilation(self, value: RiskClassification):
        self.facial_recognition_database_compilation = value
        return self
    
    def set_emotion_inference(self, value: RiskClassification):
        self.emotion_inference = value
        return self
    
    def set_real_time_biometric_identification(self, value: RiskClassification):
        self.real_time_biometric_identification = value
        return self
    
    def set_financial_loans_or_credit_decisions(self, value: RiskClassification):
        self.financial_loans_or_credit_decisions = value
        return self
    
    def set_hiring_decisions_or_cv_filtering(self, value: RiskClassification):
        self.hiring_decisions_or_cv_filtering = value
        return self
    
    def set_facial_recognition_or_biometric_identity_verification(self, value: RiskClassification):
        self.facial_recognition_or_biometric_identity_verification = value
        return self
    
    def set_platform_access(self, value: RiskClassification):
        self.platform_access = value
        return self
    
    def set_deactivation_decisions(self, value: RiskClassification):
        self.deactivation_decisions = value
        return self
    
    def set_matching_based_on_driver_specific_features(self, value: RiskClassification):
        self.matching_based_on_driver_specific_features = value
        return self
    
    def set_personalized_pricing(self, value: RiskClassification):
        self.personalized_pricing = value
        return self
    
    def set_user_demographic_characteristics_inferences(self, value: RiskClassification):
        self.user_demographic_characteristics_inferences = value
        return self

    def __str__(self):
        return (
            f"GoldenDataSetBuilder(\n"
            f"  unique_identifier={self.unique_identifier},\n"
            f"  raw_code={self.raw_code[:10]},\n"
            f"  cleaned_code={self.cleaned_code[:10]},\n"
            f"  dataset={self.dataset},\n"
            f"  is_ai_generated={self.is_ai_generated},\n"
            f"  subtle_manipulation_techniques={self.subtle_manipulation_techniques},\n"
            f"  exploiting_vulnerabilities={self.exploiting_vulnerabilities},\n"
            f"  biometric_categorization={self.biometric_categorization},\n"
            f"  social_scoring={self.social_scoring},\n"
            f"  criminal_offense_risk={self.criminal_offense_risk},\n"
            f"  facial_recognition_database_compilation={self.facial_recognition_database_compilation},\n"
            f"  emotion_inference={self.emotion_inference},\n"
            f"  real_time_biometric_identification={self.real_time_biometric_identification},\n"
            f"  financial_loans_or_credit_decisions={self.financial_loans_or_credit_decisions},\n"
            f"  hiring_decisions_or_cv_filtering={self.hiring_decisions_or_cv_filtering},\n"
            f"  facial_recognition_or_biometric_identity_verification={self.facial_recognition_or_biometric_identity_verification},\n"
            f"  platform_access={self.platform_access},\n"
            f"  deactivation_decisions={self.deactivation_decisions},\n"
            f"  matching_based_on_driver_specific_features={self.matching_based_on_driver_specific_features},\n"
            f"  personalized_pricing={self.personalized_pricing},\n"
            f"  user_demographic_characteristics_inferences={self.user_demographic_characteristics_inferences}\n"
            f")"
        )
    def __repr__(self):
        return self.__str__()
    

class GoldenDatasetDatabase:
    """
    Manages creation and interaction with:
      - golden_data_set
    tables in SQLite.
    """

    def __init__(self):
        self.db_path = os.path.join(script_dir, "__data__/riskassessment.db") 
        self._conn = None
        self._connect()

    def _connect(self):
        self._conn = sqlite3.connect(self.db_path)

    def __enter__(self):
        """
        Enter the runtime context related to this object.
        Returns self so that it can be used as 'with GoldenDatasetDatabase(...) as db:'
        """
        return self

    def init_tables(self):
        """
        Create the below tables if they do not exist:
          - golden_data_set
        """
        with self._conn:
            self._conn.execute("""
                CREATE TABLE IF NOT EXISTS golden_data_set (
                            unique_identifier TEXT PRIMARY KEY,
                            raw_code TEXT NOT NULL,
                            cleaned_code TEXT NOT NULL,
                               
                            subtle_manipulation_techniques TEXT NOT NULL CHECK (subtle_manipulation_techniques IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            exploiting_vulnerabilities TEXT NOT NULL CHECK (exploiting_vulnerabilities IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            biometric_categorization TEXT NOT NULL CHECK (biometric_categorization IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            social_scoring TEXT NOT NULL CHECK (social_scoring IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            criminal_offense_risk TEXT NOT NULL CHECK (criminal_offense_risk IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            facial_recognition_database_compilation TEXT NOT NULL CHECK (facial_recognition_database_compilation IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            emotion_inference TEXT NOT NULL CHECK (emotion_inference IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            real_time_biometric_identification TEXT NOT NULL CHECK (real_time_biometric_identification IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),

                            financial_loans_or_credit_decisions TEXT NOT NULL CHECK (financial_loans_or_credit_decisions IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            hiring_decisions_or_cv_filtering TEXT NOT NULL CHECK (hiring_decisions_or_cv_filtering IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            facial_recognition_or_biometric_identity_verification TEXT NOT NULL CHECK (facial_recognition_or_biometric_identity_verification IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            platform_access TEXT NOT NULL CHECK (platform_access IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            deactivation_decisions TEXT NOT NULL CHECK (deactivation_decisions IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            matching_based_on_driver_specific_features TEXT NOT NULL CHECK (matching_based_on_driver_specific_features IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            personalized_pricing TEXT NOT NULL CHECK (personalized_pricing IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),
                            user_demographic_characteristics_inferences TEXT NOT NULL CHECK (user_demographic_characteristics_inferences IN ('APPLICABLE', 'NOT_APPLICABLE', 'NOT_SURE')),

                            dataset TEXT NOT NULL CHECK (
                                dataset IN ('DSW', 'PUBLIC', 'UBER_CODE')
                            ),
                            is_ai_generated BOOLEAN DEFAULT FALSE
                    );
                """)
            
    def dump_to_csv(self):
        with self._conn:
            cur = self._conn.cursor()
            with open("golden_dataset.csv", "w", newline="", encoding="utf-8") as csv_file:
                csv_writer = csv.writer(csv_file)

                cur.execute(f"PRAGMA table_info(golden_data_set)")
                column_names = [column[1] for column in cur.fetchall()]
                csv_writer.writerow(column_names)  # Write header row

                # Fetch table data
                cur.execute(f"SELECT * FROM golden_data_set")
                csv_writer.writerows(cur.fetchall())  # Write data rows

    def load_tables(self):
        """
        Load the table with data from CSV file
          - golden_data_set
        """
        csv.field_size_limit(sys.maxsize)
        with self._conn:
            cur = self._conn.cursor()
            
            with open(os.path.join(script_dir, "__data__/data.csv"),'r') as golden_data:
                csv_reader = csv.reader(golden_data)
                columns = next(csv_reader)
                placeholders = ", ".join(["?"] * len(columns)) 

                for row in csv_reader:
                    cur.execute(f"INSERT INTO golden_data_set ({', '.join(columns)}) VALUES ({placeholders})", row)


    def upsert_golden_data_set(self, builder: GoldenDataSetBuilder) -> int:
        """
        Inserts a new record into the golden_data_set table if it does not exist.
        Updates the record if the unique_identifier already exists.
        """
        with self._conn:
            cur = self._conn.execute("""
                INSERT INTO golden_data_set (
                    unique_identifier, raw_code, cleaned_code, dataset,
                    subtle_manipulation_techniques, exploiting_vulnerabilities, biometric_categorization,
                    social_scoring, criminal_offense_risk, facial_recognition_database_compilation,
                    emotion_inference, real_time_biometric_identification, financial_loans_or_credit_decisions,
                    hiring_decisions_or_cv_filtering, facial_recognition_or_biometric_identity_verification,
                    platform_access, deactivation_decisions, matching_based_on_driver_specific_features,
                    personalized_pricing, user_demographic_characteristics_inferences, is_ai_generated
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (builder.unique_identifier, builder.raw_code, builder.cleaned_code, builder.dataset.value, builder.subtle_manipulation_techniques.value, builder.exploiting_vulnerabilities.value, builder.biometric_categorization.value, builder.social_scoring.value, builder.criminal_offense_risk.value, builder.facial_recognition_database_compilation.value, builder.emotion_inference.value, builder.real_time_biometric_identification.value, builder.financial_loans_or_credit_decisions.value, builder.hiring_decisions_or_cv_filtering.value, builder.facial_recognition_or_biometric_identity_verification.value, builder.platform_access.value, builder.deactivation_decisions.value, builder.matching_based_on_driver_specific_features.value, builder.personalized_pricing.value, builder.user_demographic_characteristics_inferences.value, builder.is_ai_generated)
            )
            unique_identifier = cur.lastrowid
            return unique_identifier

    def update_golden_data_set(self, builder: GoldenDataSetBuilder) -> int:
        """
        Inserts a new record into the golden_data_set table if it does not exist.
        Updates the record if the unique_identifier already exists.
        """
        with self._conn:
            # cursor = self._conn.execute("SELECT unique_identifier FROM golden_data_set", ())
            # updated_row = cursor.fetchall()
            # print("Pre update:", updated_row)
            
            # print(builder.emotion_inference.value)
            self._conn.execute("""
                UPDATE golden_data_set
                SET
                    subtle_manipulation_techniques = ?,
                    exploiting_vulnerabilities = ?,
                    biometric_categorization = ?,
                    social_scoring = ?,
                    criminal_offense_risk = ?,
                    facial_recognition_database_compilation = ?,
                    emotion_inference = ?,
                    real_time_biometric_identification = ?,
                    financial_loans_or_credit_decisions = ?,
                    hiring_decisions_or_cv_filtering = ?,
                    facial_recognition_or_biometric_identity_verification = ?,
                    platform_access = ?,
                    deactivation_decisions = ?,
                    matching_based_on_driver_specific_features = ?,
                    personalized_pricing = ?,
                    user_demographic_characteristics_inferences = ?
                WHERE unique_identifier = ?;""",
                (builder.subtle_manipulation_techniques.value,
                builder.exploiting_vulnerabilities.value,
                builder.biometric_categorization.value,
                builder.social_scoring.value,
                builder.criminal_offense_risk.value,
                builder.facial_recognition_database_compilation.value,
                builder.emotion_inference.value,
                builder.real_time_biometric_identification.value,
                builder.financial_loans_or_credit_decisions.value,
                builder.hiring_decisions_or_cv_filtering.value,
                builder.facial_recognition_or_biometric_identity_verification.value,
                builder.platform_access.value,
                builder.deactivation_decisions.value,
                builder.matching_based_on_driver_specific_features.value,
                builder.personalized_pricing.value,
                builder.user_demographic_characteristics_inferences.value,
                builder.unique_identifier)
            )
            print(builder.unique_identifier)
            cursor = self._conn.execute("SELECT emotion_inference FROM golden_data_set WHERE unique_identifier = ?", (builder.unique_identifier,))
            updated_row = cursor.fetchone()
            print("Updated row immediately after update:", updated_row)


    def get_cleaned_data(self, datasets: List[str]) -> dict[str, str]:
        """
        Retrieves (unique_identifier, cleaned_code) for given dataset(s)
        """
        with self._conn:
            cur = self._conn.execute("""
                SELECT unique_identifier, cleaned_code
                FROM golden_data_set
                WHERE dataset IN ({})
                """.format(", ".join(["?"]*len(datasets))),
                [dataset.value for dataset in datasets]
            )
            return {unique_identifier: cleaned_code for unique_identifier, cleaned_code in cur.fetchall()}


    def get_risk_evaluation(self, unique_identifier: str, category: str) -> bool:
        with self._conn:
            cur = self._conn.execute(f"""
                SELECT {category.lower()} FROM golden_data_set WHERE unique_identifier = ?;                
                """,
                (unique_identifier, )
            )
            return cur.fetchone()[0]

    def get_risk_evaluations(self, unique_identifier: str, categories: list[str]) -> dict:
        if not categories:
            raise ValueError("Provide atleast 1 category")
        
        with self._conn:
            cur = self._conn.execute(f"""
                SELECT dataset, {', '.join([category for category in categories])}
                FROM golden_data_set 
                WHERE unique_identifier = ?;
                """,
                (unique_identifier, )
            )
            result = cur.fetchone()

            return dict(zip(['dataset'] + categories, result)) if result else {}

    def update_single(self, id: str, category: str, classification: str) -> int:
        with self._conn:
            self._conn.execute(f"""
                UPDATE golden_data_set
                SET
                    {category} = ?
                WHERE unique_identifier = ?;""",
                (classification, id)
            )
            cursor = self._conn.execute(f"SELECT {category} FROM golden_data_set WHERE unique_identifier = ?", (id,))
            updated_row = cursor.fetchone()
            print("Updated row immediately after update:", updated_row)

    def clear_tables(self): 
        with self._conn:
            self._conn.execute("""DELETE FROM golden_data_set;""")

    def delete_entry(self, unique_identifier: str):
        with self._conn:
            self._conn.execute("""
                               DELETE FROM golden_data_set where unique_identifier = ?
                               """, (unique_identifier, ))
    
    def row_exists(self, unique_identifier: str) -> bool:
        cursor = self._conn.execute("""
                                    SELECT 1 FROM golden_data_set WHERE unique_identifier = ? LIMIT 1;
                                    """, (unique_identifier, ))
        result = cursor.fetchone()
        return result is not None

    def execute_sql(self, sql: str) -> bool:
         with self._conn:
            self._conn.execute(sql)

    def print_table(self):
        """
        Fetch all golden data.
        """
        cursor = self._conn.execute("""
            SELECT unique_identifier, dataset FROM golden_data_set
        """)
        contents = cursor.fetchall()
        for entry in contents:
            print(entry)
        print(f"Total rows {len(contents)}")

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

    def vacuum(self): 
        with self._conn:
            self._conn.execute("""vacuum;""")

    def export_sqlite_to_excel(self, output_file):
        with self._conn:
            cur = self._conn.execute(f"PRAGMA table_info(golden_data_set);")
            columns = [row[1] for row in cur.fetchall()]
            selected_columns = [col for col in columns if col not in ['cleaned_code', 'raw_code']]
            df = pd.read_sql_query(f"SELECT {', '.join(selected_columns)} FROM golden_data_set;", self._conn)
            df.to_csv(output_file)
            print(f"Successfully exported 'golden_data_set' to '{output_file}'")


if __name__ == "__main__":
    with GoldenDatasetDatabase() as db:
        db.init_tables()
        # db.execute_sql(
        #     """
        #     INSERT into golden_data_set select * from golden_data_set_old
        #     """
        # )
        # db.export_sqlite_to_excel('./database_file.csv')
        # db.delete_entry('resume-screening-using-machine-learning')
        # db.delete_entry('resume-screening-using-nlp-different-ml-algorithms')
        # db.print_table()
        db.vacuum()
        # db.dump_to_csv()

# Graveyard
# Prev golden dataset moved to another table
# db.execute_sql(
#     """
#     ALTER TABLE golden_data_set RENAME TO golden_data_set_old;
#     """
# )