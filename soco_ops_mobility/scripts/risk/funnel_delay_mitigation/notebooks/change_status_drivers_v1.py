import pandas as pd
import numpy as np
import re
import datetime
import random
import matplotlib.pyplot as plt
import os
from queryrunner_client import Client
import time
pd.options.display.max_columns = None


path='/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/funnel_delay_mitigation'


def main_change_status():
    stuck_drivers = read_stuck_drivers()
    tag_driver(stuck_drivers)

def read_stuck_drivers():
    current_date = datetime.datetime.now().date().strftime(format='%Y-%m-%d')
    stuck_drivers_8 = pd.read_csv(f"{path}/data/data_country_8_{current_date}.csv", sep = ",")
    stuck_drivers_36 = pd.read_csv(f"{path}/data/data_country_36_{current_date}.csv", sep = ",")
    stuck_drivers_136 = pd.read_csv(f"{path}/data/data_country_136_{current_date}.csv", sep = ",")
    stuck_drivers_185 = pd.read_csv(f"{path}/data/data_country_185_{current_date}.csv", sep = ",")
    df_soco = pd.concat([stuck_drivers_8, stuck_drivers_36,stuck_drivers_136,stuck_drivers_185], ignore_index=True)  
    return df_soco

def tag_driver(stuck_drivers):
    for driver in stuck_drivers["driver_uuid"]:
        if stuck_drivers.shape[0] > 0:
            add_user_tag(user_uuid=driver, tag="[SoCo]funnel_delay_mitigation_status_changed_from_PI_to_applied")
    return

def add_user_tag(user_uuid='', tag=None):
    add_tag_template = ( # add tag
        '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
        '''-s populous -m UserService::createUserTag '''
        '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
        '''--request '{{"name":"{tag_name}","userUuid":"{user_uuid}","note":"{note}"}}' '''
        '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
        '''--caller 'yab-{ldap}' '''
        '''--timeout=30000'''
    )

    uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')

    success = 0
    error = 0

    uuid = user_uuid

    if not uuid_regex.search(uuid):
        print("Not a uuid : {uuid}".format(uuid=uuid))


    add_tag = add_tag_template.format(
        tag_name=tag, 
        user_uuid=user_uuid, 
        note='',
        email='mtala@uber.com',
        ldap='mtala'
    )

    tagging_info = os.system(add_tag)

    if tagging_info != 0:
        print("Error with uuid: {user_uuid}".format(user_uuid=user_uuid))
        error += 1
    else:
        success += 1

    if (success + error) % 100 == 0:
        #print('Progress for {0}: {1} of {2} ({3:.0%})'.format(tag, success + error, 1, (success + error)*1./1))
        pass
    #time.sleep(.1)

    return [success, error]


