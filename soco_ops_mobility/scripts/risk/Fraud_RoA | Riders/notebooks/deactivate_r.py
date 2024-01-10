import pandas as pd
import os.path
from queryrunner_client import Client
pd.options.display.max_columns = None
import sys
sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/src/others')
from styled_table import styled_table 

path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Fraud_RoA | Riders'


def run_query(today):
    ldap = 'mtala'
    id_query = 'gfLpUVFkb' 
    if os.path.exists(f"{path}/potencial_fraud_riders/{today}.csv"):
        print("Data already exists")
        df_query = pd.read_csv(f"{path}/potencial_fraud_riders/{today}.csv")
    else:
        print("Running query...")
        qr_client = Client(user_email=f'{ldap}@uber.com')
        qr_cursor = qr_client.execute_report(report_id=id_query)
        df_query = pd.DataFrame(qr_cursor.load_data())
        df_query.to_csv(f"{path}/potencial_fraud_riders/{today}.csv")
    
    return df_query
    

def remove_deactivated_riders_from_csv(): *** nose pensar de nuevo
    pass

def add_todays_riders_to_csv():
## leer el csv del día anterior y agregar los de hoy
    pass



2.luego lo analizo en este script
--> reviso que tenga más de 7 trips Y ANALIZo
--> los que son banned les quito el tag y les agrego otro de que fueron baneados y los paso al csv deactivated

3. crear flows y comms

 