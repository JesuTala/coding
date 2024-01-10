import pandas as pd
from datetime import datetime, timedelta
from time import sleep
import os
import re
import sys
import pandas as pd

# Define global variables
base_path = "/home/bcheleon/bcheleon_nfs/unlocking_CC"
date_csv = (datetime.now()).strftime(format='%Y_%m_%d')  # today
csv_path = sys.argv[1]
csvs_out_dir = sys.argv[2] if len(sys.argv) > 2 else None

# Declare methods to Tag through populus service
ldap = 'bcheleon'
email = 'bcheleon@uber.com'

def tag_users(uuid_list, tag_name, note):
    add_tag_template = ( # add tag #/etc/uber/hyperbahn/hosts.json 
        '''yab --peer-list /home/bcheleon/bcheleon_nfs/Automations/Flash Fraud RoA/tagger/hosts.json ''' #/mnt/cephfs/hadoop-compute/phoenix/raghavg/odmm/fievel/risk/uflow/uflow-streaming/src/main/resources/specs/hyperbahn/hosts.json ''' 
        '''-s populous -m UserService::createUserTag '''
        '''-t "/home/bcheleon/bcheleon_nfs/Automations/Flash Fraud RoA/tagger/populus.thrift" '''
        '''--request '{{"name":"{tag_name}","userUuid":"{user_uuid}","note":"{note}"}}' '''
        '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
        '''--caller 'yab-{ldap}' '''
        '''--timeout=30000'''
    )
    
    uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')
    
    success = 0
    error = 0

    for uuid in uuid_list:
        
        if not uuid_regex.search(uuid):
            print("Not a uuid : {uuid}".format(uuid=uuid))
            continue
        
        tag_name = tag_name
        user_uuid = uuid
        note = note
        
        add_tag = add_tag_template.format(
            tag_name=tag_name, 
            user_uuid=user_uuid, 
            note=note,
            email=email,
            ldap=ldap
        )
        print(add_tag)
        tagging_info = os.system(add_tag)

        if tagging_info != 0:
            print("Error with uuid: {user_uuid}".format(user_uuid=user_uuid))
            error += 1
        else:
            success += 1
        
        if (success + error) % 100 == 0:
            print('Progress for {0}: {1} of {2} ({3:.0%})'.format(tag_name, success + error, len(uuid_list), (success + error)*1./len(uuid_list)))
        
        sleep(.1)
        
    return [success, error]

def untag_users(uuid_list, tag_name, note):
    delete_tag_template = ( # add tag
        '''yab --peer-list /home/bcheleon/bcheleon_nfs/Automations/Flash Fraud RoA/tagger/hosts.json '''
        '''-s populous -m UserService::deleteUserTag '''
        '''-t "/home/bcheleon/bcheleon_nfs/Automations/Flash Fraud RoA/tagger/populus.thrift" '''
        '''--request '{{"tagName":"{tag_name}","userUuid":"{user_uuid}"}}' '''
        '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
        '''--caller 'yab-{ldap}' '''
        '''--timeout=30000'''
    )
    
    uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')
    
    success = 0
    error = 0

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

# Read Drivers Tags Information
df = pd.read_csv(csv_path) #base_path + '/CL/prev_week_{}.csv'.format(date_csv))

tag_used = []
# dict_tags_drivers = { 'tag_name_1' : [list of drivers uuids tag 1],  ...}
dict_tags_drivers = {}
counter_drivers_tagged = 0
counter_drivers_failed = 0
for tag in df['to_tag']:
    
    if tag not in tag_used and str(tag).lower() != 'nan':
        
        tag_used.append(tag)

        df_final = df[df['to_tag'] == tag][['driver_uuid']]
        df_final = df_final.drop_duplicates(subset='driver_uuid', keep='first', inplace=False).reset_index(drop=True)
            
            
        # ONLY IF TESTING 
        #tag += '_TEST'
        #tagging_info = tag_users(df_final['driver_uuid'][:1], tag, '')
        #tagging_info = [len(df_final),0] #tag_users(df_final['driver_uuid'], tag, '')

        # PROD
        tagging_info = tag_users(df_final['driver_uuid'], tag, '')
        #tagging_info = [len(df_final['driver_uuid']), 0]
        print('\nApplied tag {0} into {1} users. Failed with {2} users.'.format(tag, tagging_info[0], tagging_info[1]))
        

        # Save the files
        if csvs_out_dir:
            df_final.to_csv(csvs_out_dir + '{}_{}.csv'.format(tag.split('|')[-1], date_csv), index = False, header = False)
            print('File created: ' + csvs_out_dir + '{}_{}.csv'.format(tag.split('|')[-1], date_csv))
        
    else:
        continue


