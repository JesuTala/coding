#!/usr/bin/env python

"""soco_populator-tagger.py: Uber South Cone Mobility Operations that add tags and traits."""

__author__      = "Diego Sapunar (@dsapunar)"
__copyright__   = "Uber South Cone Mobility Operations 2021"

import pandas as pd

import sys
sys.path.append('../../src/modules/populous')

from populous import PopulousClient
pc = PopulousClient()

if __name__ == "__main__":
    df = pd.read_csv('actioned_drivers.csv')
    for index,row in df.iterrows():
        populous_action = row['populous_action']
        try:
            if populous_action == 'add_user_tag':
                pc.add_user_tag(user_uuid=row['uuid'],
                tag = row['populous_value'])
        
            elif populous_action == 'delete_user_tag':
                pc.remove_user_tag(user_uuid=row['uuid'],
                tag = row['populous_value'])
            
            elif populous_action == 'add_user_note':
                pc.add_user_note(user_uuid=row['uuid'],
                note = row['populous_value'])

            elif populous_action == 'add_vehicle_trait':
                pc.add_vehicle_trait(vehicle_uuid=row['uuid'],
                trait_uuid = row['populous_value'])

            elif populous_action == 'add_user_trait':
                pc.add_user_trait(user_uuid=row['uuid'],
                trait_uuid = row['populous_value'])
        except:
                print 'Error', populous_action
                pass
    