# Import helpers
import sys
sys.path.append('../../../src/modules/populous')
from populous import PopulousClient

import pandas as pd

pc = PopulousClient()

df = pd.read_csv('./BAAF-actioned_drivers-last.csv')

tag = 'latam_risk_dup_bank_fingerprint_action'

for index,row in df.iterrows():
    try:
        pc.add_user_tag(user_uuid = row['driver_uuid'], tag = tag)
    except:
        try:
            pc.add_user_tag(user_uuid = row['driver_uuid'], tag = tag)
        except:
            print("Error tagging a user . . .")
    print(str(index+1) + "/" + str(df.shape[0]))