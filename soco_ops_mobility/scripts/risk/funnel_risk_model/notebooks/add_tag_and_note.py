import os
import random
import string
from datetime import datetime 
import datetime
import pandas as pd
import sys
import re

sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/src/modules')
from querybuilder import QueryBuilder

populous_drift_dir = "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift"
yab_name = 'mtala'
uber_email = yab_name+'@uber.com'

def main_tag_note(df_risky_drivers):
    tag_driver(df_risky_drivers)


def tag_driver(df_risky_drivers):
    for driver in df_risky_drivers["driver_uuid"]:
        if df_risky_drivers.shape[0] > 0:
            add_tag_note(user_uuid=driver, tag="latam_funnel_risk_model_true_nogl")
    return

def add_tag_note(user_uuid='', tag=None, note='Funnel Risk Model Actions'):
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
        note=note,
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


