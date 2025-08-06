from golden_data_db import GoldenDatasetDatabase
from experiment_db import LLMExperimentDatabase

# Setup the Sqlite tables 
with GoldenDatasetDatabase() as db:
    db.init_tables()
    db.load_tables()    # Golden data set is stored in the DB & for loading the table, we insert the CSV contents 

with LLMExperimentDatabase() as db:
    db.init_tables()