import ujson
#from tchannel import thrift
#from tchannel.sync import TChannel
from builtins import NotImplementedError, ReferenceError
import os
import re
from time import sleep

class PopulousClient(object):
    # client for populous service 
    # load know_peers from a public file somewhere (?)
    def __init__(self):
        # Declare methods to Tag through populous service
        self.ldap = 'mtala'
        self.email = 'mtala@uber.com'
        '''
        with open("/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json") as f:
            known_peers = ujson.load(f)
        
        # create a tchannel     
        self.tchannel = TChannel(name = "tcurl", known_peers = known_peers)

        dir_path = os.path.dirname(__file__)
        self.populous_service= thrift.load(path = "{}/populous.thrift".format(dir_path), 
                                           service="populous")

        self.vehicles_service= thrift.load(path = "{}/vehicles.thrift".format(dir_path), 
                                    service="vehicles")
        '''

    '''
    def bulk_add_tag(self, users_uuids=[], tag=None):
        future = self.tchannel.thrift(
             self.populous_service.UserService.updateUserTagBulk(
              userUuids=users_uuids,
              name=tag
            )
        )

        result = future.result()
        if result.status == 0:
            return result.body
        else:
            raise RuntimeError('tagged bulk failed, status = {0}'.format(result.status))
            #return None 
    '''
    def bulk_add_tag(self, users_uuids=[], tag=None):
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

        for uuid in users_uuids:
            
            if not uuid_regex.search(uuid):
                print("Not a uuid : {uuid}".format(uuid=uuid))
                continue
            
            add_tag = add_tag_template.format(
                tag_name=tag, 
                user_uuid=uuid, 
                note='',
                email=self.email,
                ldap=self.ldap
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

    '''
    def add_user_tag(self, user_uuid='', tag=None):
        # add tag to one uuid
        future = self.tchannel.thrift(
             self.populous_service.UserService.createUserTag(
              userUuid = user_uuid,
              name = tag
            )
        )

        result = future.result()
        if result.status == 0:
            return result.body
        else:
            raise RuntimeError('tagged user failed, status = {0}'.format(result.status))
            #return None
    ''' 
    def add_user_tag(self, user_uuid='', tag=None):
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
            email=self.email,
            ldap=self.ldap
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
        
        sleep(.1)
            
        return [success, error]

    def remove_user_tag(self, user_uuid='', tag=None):
        add_tag_template = ( # add tag
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s populous -m UserService::deleteUserTag '''
            '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
            '''--request '{{"tagName":"{tag}","userUuid":"{user_uuid}"}}' '''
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
            tag=tag, 
            user_uuid=user_uuid, 
            email=self.email,
            ldap=self.ldap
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

        sleep(.1)

        return [success, error]

    def add_user_trait(self, user_uuid='', trait_uuid=''):
        add_trait_template = ( # add tag
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s populous -m UserService::addUserTrait '''
            '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
            '''--request '{{"traitUuid":"{trait_uuid}","userUuid":"{user_uuid}"}}' '''
            '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
            '''--caller 'yab-{ldap}' '''
            '''--timeout=30000'''
        )

        uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')

        success = 0
        error = 0

        uuid = user_uuid

        if not uuid_regex.search(uuid):
            print("Not a user_uuid : {uuid}".format(uuid=uuid))

        if not uuid_regex.search(trait_uuid):
            print("Not a trait_uuid : {trait_uuid}".format(trait_uuid=trait_uuid))


        add_trait = add_trait_template.format(
            trait_uuid=trait_uuid, 
            user_uuid=user_uuid, 
            email=self.email,
            ldap=self.ldap
        )
        print(add_trait)
        tagging_info = os.system(add_trait)

        if tagging_info != 0:
            print("Error with user uuid: {user_uuid}".format(user_uuid=user_uuid))
            error += 1
        else:
            success += 1

        if (success + error) % 100 == 0:
            print('Progress for {0}: {1} of {2} ({3:.0%})'.format(trait_uuid, success + error, 1, (success + error)*1./1))

        sleep(.1)

        return [success, error]

    def remove_user_trait(self, user_uuid='', trait_uuid=''):
        remove_trait_template = ( # add tag
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s populous -m UserService::removeUserTrait '''
            '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
            '''--request '{{"traitUuid":"{trait_uuid}","userUuid":"{user_uuid}"}}' '''
            '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
            '''--caller 'yab-{ldap}' '''
            '''--timeout=30000'''
        )

        uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')

        success = 0
        error = 0

        uuid = user_uuid

        if not uuid_regex.search(uuid):
            print("Not a user_uuid : {uuid}".format(uuid=uuid))

        if not uuid_regex.search(trait_uuid):
            print("Not a trait_uuid : {trait_uuid}".format(trait_uuid=trait_uuid))


        remove_trait = remove_trait_template.format(
            trait_uuid=trait_uuid, 
            user_uuid=user_uuid, 
            email=self.email,
            ldap=self.ldap
        )
        print(remove_trait)
        tagging_info = os.system(remove_trait)

        if tagging_info != 0:
            print("Error with user uuid: {user_uuid}.. ERROR: {tagging_info}".format(user_uuid=user_uuid, tagging_info=tagging_info))
            error += 1
        else:
            success += 1

        if (success + error) % 100 == 0:
            print('Progress for {0}: {1} of {2} ({3:.0%})'.format(trait_uuid, success + error, 1, (success + error)*1./1))

        sleep(.1)

        return [success, error]

    def add_user_note(self, user_uuid='', note=''):
        add_tag_template = ( # add tag
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s populous -m UserService::createUserNote '''
            '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
            '''--request '{{"userUuid":"{user_uuid}","note":"{note}"}}' '''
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
        
        user_uuid = uuid
        note = note
        
        add_tag = add_tag_template.format(
            user_uuid=user_uuid, 
            note=note,
            email=self.email,
            ldap=self.ldap
        )
        print(add_tag)
        tagging_info = os.system(add_tag)

        if tagging_info != 0:
            print("Error with uuid: {user_uuid}".format(user_uuid=user_uuid))
            error += 1
        else:
            success += 1
        
        if (success + error) % 100 == 0:
            print('Progress for {0}: {1} of {2} ({3:.0%})'.format(note, success + error, 1, (success + error)*1./1))
        
        sleep(.1)
            
        return [success, error]

    def add_vehicle_trait(self, vehicle_uuid='', trait_uuid=''):

        add_trait_template = (
            #'''yab --peer-list /etc/uber/hyperbahn/hosts.json '''
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s vehicles -m VehicleService::addTraitToVehicle '''
            '''-t /home/udocker/piero.d/VehicleAgeRecife/vehicles.thrift '''
            '''--request '{{"vehicleUUID":"{vehicle_uuid}","vehicleTraitUUID":"{trait_uuid}"}}' '''
            '''--header 'X-Auth-Params-Email:piero.d@uber.com' --header 'X-Uber-Source:yab-piero.d' '''
            '''--caller 'yab-piero.d' '''
        )
        
        uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')
        
        success = 0
        error = 0

        uuid = user_uuid
            
        if not uuid_regex.search(uuid):
            print("Not a uuid : {uuid}".format(uuid=uuid))
        
        tag_name = tag_name
        user_uuid = uuid
        note = note
        
        add_trait = add_trait_template.format(
            vehicle_uuid=vehicle_uuid, 
            trait_uuid=trait_uuid,
            email=self.email,
            ldap=self.ldap
        )
        print(add_trait)
        tagging_info = os.system(add_trait)

        if tagging_info != 0:
            print("Error with uuid: {vehicle_uuid}".format(vehicle_uuid=vehicle_uuid))
            error += 1
        else:
            success += 1
        
        if (success + error) % 100 == 0:
            print('Progress for trait {0}: {1} of {2} ({3:.0%})'.format(trait_uuid, success + error, 1, (success + error)*1./1))
        
        sleep(.1)
            
        return [success, error]

    # Does not work well
    def check_if_tagged(self, users_uuid='', tags=''):
        if isinstance(tags, str):
            tags = [tags]
            
        elif not isinstance(tags, list):
            raise Exception("Tag(s) need to be a string or list of strings")
            
        elif not all(isinstance(elem, str) for elem in tags):
            raise Exception("Tag(s) need to be a string or list of strings")
        
        '''
        future = self.tchannel.thrift(
             self.populous_service.UserService.hasUserTags(
              userUuid = users_uuid,
              names = tags
            )
        )

        result = future.result()
        if result.status == 0:
            if set(tags) == set(result.body): return True
            else: return False
            
        else:
            raise RuntimeError('tag validation failed, status = {0}'.format(result.status))
            #return None
        '''

        check_if_tagged = ( 
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s populous -m UserService::hasUserTags '''
            '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
            '''--request '{{"names":"{tags}","userUuid":"{users_uuid}"}}' '''
            '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
            '''--caller 'yab-{ldap}' '''
            '''--timeout=30000'''
        )
        
        check_tag = check_if_tagged.format(
            tags=tags, 
            users_uuid=users_uuid, 
            email=self.email,
            ldap=self.ldap
        )
        print(check_tag)
        tagging_info = os.system(check_tag)
        print(tagging_info)
        if tagging_info != 0:
            return True
        else:
            return False
    
    '''
    def change_driver_flow(self, driver_uuid='', driver_flow_code=''):
        # change flow to one uuid
        future = self.tchannel.thrift(
             self.populous_service.UserService.setDriverFlowType(
              driverUuid = driver_uuid,
              driverFlowType = driver_flow_code
            )
        )

        result = future.result()
        if result.status == 0:
            return result.body
        else:
            raise RuntimeError('flow change failed, status = {0}'.format(result.status))
            #return None
    '''

    def change_driver_flow(self, driver_uuid='', driver_flow_code=''):
        change_driver_flow_template = ( # add tag
            '''yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json '''
            '''-s populous -m UserService::setDriverFlowType '''
            '''-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" '''
            '''--request '{{"driverUuid":"{driver_uuid}","driverFlowType":{driver_flow_code}}}' '''
            '''--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' '''
            '''--caller 'yab-{ldap}' '''
            '''--timeout=30000'''
        )
        
        uuid_regex = re.compile('[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}')
        
        success = 0
        error = 0

        uuid = driver_uuid
            
        if not uuid_regex.search(uuid):
            print("Not a uuid : {uuid}".format(uuid=uuid))
        
        
        change_flow = change_driver_flow_template.format(
            driver_uuid=driver_uuid, 
            driver_flow_code=driver_flow_code,
            email=self.email,
            ldap=self.ldap
        )
        print(change_flow)
        tagging_info = os.system(change_flow)

        if tagging_info != 0:
            print("Error with driver uuid: {driver_uuid}".format(driver_uuid=driver_uuid))
            error += 1
        else:
            success += 1
        
        if (success + error) % 100 == 0:
            print('Progress for {0}: {1} of {2} ({3:.0%})'.format(driver_uuid, success + error, 1, (success + error)*1./1))
        
        sleep(.1)
            
        return [success, error]
    #@classmethod
    #def check_if_tagged(cls):
    #    raise NotImplementedError('TODO')