import pandas as pd
import numpy as np
import re
from datetime import datetime, timedelta
import random
import matplotlib.pyplot as plt
import os
from queryrunner_client import Client
import time
pd.options.display.max_columns = None

#funnel_delay_mitigation_change_status_to_applied

def read_fraud_drivers():
    fraud_drivers = pd.read_csv("/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Fraud_RoA_3/data/data.csv", sep = ",")
    print(fraud_drivers)
    return fraud_drivers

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
    print(add_tag)
    tagging_info = os.system(add_tag)

    if tagging_info != 0:
        print("Error with uuid: {user_uuid}".format(user_uuid=user_uuid))
        error += 1
    else:
        success += 1

    if (success + error) % 100 == 0:
        print('Progress for {0}: {1} of {2} ({3:.0%})'.format(tag, success + error, 1, (success + error)*1./1))

    time.sleep(.1)

    return [success, error]


def tag_driver(fraud_drivers):
    for driver in fraud_drivers["driver_uuid"]:
        if fraud_drivers.shape[0] > 0:
            add_user_tag(user_uuid=driver, tag="driver_second_time_offender_roa_fraud_vf")

    return


def main_tagging():

    fraud_drivers = read_fraud_drivers()
    tag_driver(fraud_drivers)
    
    return

main_tagging()