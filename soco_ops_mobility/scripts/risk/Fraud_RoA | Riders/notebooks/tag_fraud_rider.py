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




def add_user_tag(user_uuid='', tag_name):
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


def tag_rider(fraud_riders, tag_name):
    for rider in fraud_riders["rider_uuid"]:
        if fraud_riders.shape[0] > 0:
            add_user_tag(user_uuid=rider, tag_name=tag_name)

    return


