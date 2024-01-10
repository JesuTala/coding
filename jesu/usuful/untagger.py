import pandas as pd
from datetime import datetime, timedelta
from time import sleep
import os
import re
import sys
import pandas as pd
import csv

# Define global variables

date_csv = (datetime.now()).strftime(format='%Y_%m_%d')  # today
csv_path = "/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Fraud_RoA_3/data/data.csv"
csvs_out_dir = sys.argv[2] if len(sys.argv) > 2 else None
tag_name= 'driver_second_time_offender_roa_fraud'

# Declare methods to Tag through populus service
ldap = 'mtala'
email = 'mtala@uber.com'

def data_to_list():
    list_ = []

    with open(csv_path, 'r') as file:
        csv_reader = csv.reader(file)
        next(csv_reader, None)
        # Iterar sobre cada fila del archivo CSV
        for row in csv_reader:
            if row:  # Verificar si la fila no está vacía
                list_.append(row[0])  # Añadir el primer elemento de cada fila a la lista

    return list_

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

def untag_users(uuid_list, tag_name, note):
    delete_tag_template = ( # add tag
        '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
        '''-s populous -m UserService::deleteUserTag '''
        '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
        '''--request '{{"tagName":"{tag_name}","userUuid":"{user_uuid}"}}' '''
        '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
        '''--caller 'yab-{ldap}' '''
        '''--timeout=30000'''
    )
    
    uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')

    success = 0
    error = 0

    print(uuid_list)

    for uuid in uuid_list:
        if not uuid_regex.search(uuid):
            print("Not a uuid : {uuid}".format(uuid=uuid))
            continue
        
        tag_name = tag_name
        user_uuid = uuid
        note = note
        
        delete_tag = delete_tag_template.format(
            tag_name=tag_name, 
            user_uuid=user_uuid, 
            email=email,
            ldap=ldap
        )
        tagging_info = os.system(delete_tag)

        if tagging_info != 0:
            print("Error with uuid: {user_uuid}".format(user_uuid=user_uuid))
            error += 1
        else:
            success += 1
        
        if (success + error) % 100 == 0:
            print('Progress for {0}: {1} of {2} ({3:.0%})'.format(tag_name, success + error, len(uuid_list), (success + error)*1./len(uuid_list)))
        
        sleep(.1)
        
    return [success, error]

''''
# Read Drivers Tags Information
df = pd.read_csv(csv_path) #base_path + '/CL/prev_week_{}.csv'.format(date_csv))

tag_used = []
# dict_tags_drivers = { 'tag_name_1' : [list of drivers uuids tag 1],  ...}
dict_tags_drivers = {}
for tag in df['to_tag']:
    
    if tag not in tag_used and str(tag).lower() != 'nan' and tag == tag_name:
        print(tag)
        df['driver_uuid']
        tag_used.append(tag)
        
        df_final = df[df['to_tag'] == tag][['driver_uuid']]
        df_final = df_final.drop_duplicates(subset='driver_uuid', keep='first', inplace=False).reset_index(drop=True)

        
        
            
        # ONLY IF TESTING 
        #tag += '_TEST'
        #tagging_info = tag_users(df_final['driver_uuid'][:1], tag, '')
        #tagging_info = [len(df_final),0] #tag_users(df_final['driver_uuid'], tag, '')

        # PROD
        tagging_info = tag_users(df_final['driver_uuid'], tag, '')
        ####tagging_info = [len(df_final['driver_uuid']), 0]
        print('\nApplied untag {0} into {1} users. Failed with {2} users.'.format(tag, tagging_info[0], tagging_info[1]))
        

        # Save the files
        #if csvs_out_dir:
        #    df_final.to_csv(csvs_out_dir + '{}_{}.csv'.format(tag.split('|')[-1], date_csv), index = False, header = False)
        #    print('File created: ' + csvs_out_dir + '{}_{}.csv'.format(tag.split('|')[-1], date_csv))
        
    else:
        continue
    print(len(df_final))
'''
list_uuids = data_to_list()
untag_users(list_uuids, tag_name, note=None)