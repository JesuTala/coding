import pandas as pd
from datetime import datetime, timedelta
from time import sleep
import os
import re
import sys
import pandas as pd



# Declare methods to Tag through populus service
ldap = 'fhohlberg'
email = 'fhohlberg@uber.com'

def tag_users(uuid_list, tag_name, note):
    add_tag_template = ( # add tag
        '''yab --peer-list /etc/uber/hyperbahn/hosts.json '''
        '''-s populous -m UserService::createUserTag '''
        '''-t "/home/fhohlberg/fhohlberg_nfs/unlocking_CC/tagger/populus.thrift" '''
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
        '''yab --peer-list /etc/uber/hyperbahn/hosts.json '''
        '''-s populous -m UserService::deleteUserTag '''
        '''-t "/home/fhohlberg/fhohlberg_nfs/unlocking_CC/tagger/populus.thrift" '''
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

tagging_info = untag_users(['463d7499-45cd-4930-a7a5-fab45a3eeeaf'], 'TEST', '')
print('\nApplied tag {0} into {1} users. Failed with {2} users.'.format('TEST', tagging_info[0], tagging_info[1]))




