# Import helpers
import sys
sys.path.append('../../../src/modules/populous')
from populous import PopulousClient

import pandas as pd

pc = PopulousClient()
df = pd.read_csv('./to_tag-last.csv')


for index,row in df.iterrows():
    try:
        if row['country_name'] != 'Argentina':
            pc.add_user_tag(user_uuid = row['driver_uuid'], tag = 'latam_soco_su_behavior_actioning')
        pc.add_user_tag(user_uuid = row['driver_uuid'], tag = 'latam_funnel_risk_model_true_nogl')
    except:
        try:
            if row['country_name'] != 'Argentina':
                pc.add_user_tag(user_uuid = row['driver_uuid'], tag = 'latam_soco_su_behavior_actioning')
            pc.add_user_tag(user_uuid = row['driver_uuid'], tag = 'latam_funnel_risk_model_true_nogl')
        except:
            print("Error tagging a user . . .")
    print(str(index+1) + "/" + str(df.shape[0]))