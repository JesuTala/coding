# Import helpers
import sys
sys.path.append('../../../src/modules/populous')
from populous import PopulousClient

import pandas as pd

pc = PopulousClient()

df = pd.read_csv('./actioned_drivers.csv')

for index,row in df.iterrows():
    try:
        pc.add_user_tag(user_uuid = row['uuidtoreject'], tag = row['tag'])
    except:
        try:
            pc.add_user_tag(user_uuid = row['uuidtoreject'], tag = row['tag'])
        except:
            print("Error tagging a user . . .")
    print(str(index+1) + "/" + str(df.shape[0]))