#!/usr/bin/env python

"""querybuilder.py: Utils for using Queryrunner Client."""

__author__      = "Diego Sapunar (@dsapunar)"
__copyright__   = "Uber South Cone Mobility Operations 2021"

from queryrunner_client import Client, ResultError, ServiceError


def querybuilder_decorator(func):
    def wrapper(*args, **kwargs):
        tries = 0
        n_tries = 4
        while tries <= n_tries:
            try:
                return func(*args, **kwargs)
            except ServiceError as e:
                print('retrying to a ServiceError, attempt {}'.format(tries))
                tries +=1 
#                 sleep(pow(2, tries))
    return wrapper


class QueryBuilder():
    def __init__(self, consumer_name="soco_ops", user_email=None, interactive=True):
        
        # Construct the client with your service name.
        # Turn interactive mode off means errors are raised instead of silently logged.
        try:
            self.client = Client(consumer_name=consumer_name, interactive=interactive)
        except:
            self.client = Client(user_email=user_email, interactive=interactive)


    @querybuilder_decorator
    def execute_query_from_report(self, report_id_str, timeout=1800, datacenter='phx2', pii=False):
        '''
        This will submit the execution to Queryrunner and poll for results of the published report.
        
        Params:
            - report_id_str (str): Published report_id.
            - timeout (int): optional timeout param in seconds. Default: 1800.
            - datacenter (str): optional datacenter to execute the report. Default: 'phx2'.
            - pii (boolean): optional use pii to execute the report. Default: False.
            
        Output:
            - df (DataFrame): respults of the query in a pandas DataFrame.
        '''
        
        df= self.client.execute_report(report_id=report_id_str,
                                       timeout=timeout,
                                       datacenter=datacenter,
                                       pii=pii).to_pandas(read_csv_kwargs={'na_values':'\\N'})
        return df

    
    @querybuilder_decorator
    def execute_query_from_report_with_params(self, report_id_str, params, timeout=1800, datacenter='phx2', pii=False):
        '''
        This will submit the execution to Queryrunner with the params and poll for results of the published report.
        
        Params:
            - report_id_str (str): published report_id.
            - params (dict): dictionary with the params for executing the report.
            - timeout (int): optional timeout param in seconds. Default: 1800.
            - datacenter (str): optional datacenter to execute the report. Default: 'phx2'.
            - pii (boolean): optional use pii to execute the report. Default: False.
            
        Output:
            - df (DataFrame): respults of the query in a pandas DataFrame.
        '''
        
        df = self.client.execute_report(report_id=report_id_str, 
                                        parameters = params,
                                        timeout=timeout,
                                        datacenter=datacenter,
                                        pii=pii).to_pandas(read_csv_kwargs={'na_values':'\\N'})
        return df

    
    @querybuilder_decorator
    def execute_query_from_sql_str(self, query_str, timeout=1800, datacenter='phx2', pii=False):
        '''
        This will submit the execution to Queryrunne and poll for results of the SQL statetemnt query_str.
        
        Params:
            - query_str (str): SQL statement.
            - timeout (int): optional timeout param in seconds. Default: 1800.
            - datacenter (str): optional datacenter to execute the report. Default: 'phx2'.
            - pii (boolean): optional use pii to execute the report. Default: False.
            
        Output:
            - df (DataFrame): respults of the query in a pandas DataFrame.
        '''
        
        df = self.client.execute('presto', query_str,
                                 timeout=timeout, datacenter=datacenter,
                                 pii=pii).to_pandas(read_csv_kwargs={'na_values':'\\N'})
        return df