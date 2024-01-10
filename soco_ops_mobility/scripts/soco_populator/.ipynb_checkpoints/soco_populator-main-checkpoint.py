#!/usr/bin/env python

"""soco_populator.py: Uber South Cone Mobility Operations that add tags and traits."""

__author__      = "Diego Sapunar (@dsapunar)"
__copyright__   = "Uber South Cone Mobility Operations 2021"

# Import helpers
import sys
sys.path.append('../../src/')
from modules.querybuilder import QueryBuilder
from modules.mailer import send_email

# Import libraries & dependencies
import os
import json
import pandas as pd
import time
from datetime import datetime

# Import global variables
from variables import FROM_EMAIL, SUBJECT_EMAIL, BODY_EMAIL
DATE_EMAIL = datetime.now()
qb_client = QueryBuilder(consumer_name='soco_ops', interactive=True)


def get_data_from_qb(qb_client, qb_action, qb_report_id, qb_params={}):
    if qb_action == "execute_query_from_report":
        df = qb_client.execute_query_from_report(report_id_str=qb_report_id)
    elif qb_action == "execute_query_from_report_with_params":
        df = qb_client.execute_query_from_report_with_params(report_id_str=qb_report_id, params=qb_params)
    return df


if __name__ == "__main__":
    # try:
    # Getting params from JSON file
    json_file = open('params.json',)
    data_params = json.load(json_file)

    df = pd.DataFrame(columns=['uuid', 'country_name', 'populous_action', 'populous_value'])  # DataFrame to export

    for i, process in enumerate(data_params):
        try:
            print(f"Process: {process}...")

            # Cadency checker
            cadence = data_params[process]["cadence"]
            last_execution_datetime =  datetime.fromtimestamp(data_params[process]["last_execution_ts"])
            current_datetime = datetime.now()
            time_delta_last_execution_minutes = ((current_datetime - last_execution_datetime).total_seconds())/60

            if cadence < time_delta_last_execution_minutes:
                # Getting data
                qb_action = data_params[process]["qb_action"]
                qb_report_id = data_params[process]["qb_report_id"]
                qb_params = data_params[process]["qb_params"]
                df_process = get_data_from_qb(qb_client=qb_client, 
                                    qb_action=qb_action,
                                    qb_report_id=qb_report_id, 
                                    qb_params=qb_params)
            
                # Adding proccess variables
                data_params[process]["last_execution_ts"] = time.time()
                data_params[process]["last_execution_str"] = datetime.now().strftime("%m/%d/%Y, %H:%M:%S")

                print(f"Process length: {len(df_process)}")

                # Creating populous actions and values
                if len(df_process) > 0:
                    df_process_aux = df_process.copy()
                    df_process = pd.DataFrame()
                    for index,row in df_process_aux.iterrows():
                        actions = []
                        values = []
                        d = {}
                        if len(data_params[process]["populous_actions"]) > 0:
                            for a in data_params[process]["populous_actions"]:
                                actions.append(a['action'])
                                values.append(a['value'])
                                d['populous_action'] = actions
                                d['populous_value'] = values
                        else:
                            d['populous_action'] = []
                            d['populous_value'] = []
                        df_aux = pd.DataFrame.from_dict(data=d)
                        df_aux['uuid'] = row['uuid']
                        df_aux['country_name'] = row['country_name']
                        df_aux = df_aux[['uuid', 'country_name', 'populous_action', 'populous_value']]
                        df_process = pd.concat([df_process,df_aux])
                    del df_process_aux  # clean memory

                # Create df to populous service usage in Python2
                populous_flag = data_params[process]["populous_flag"]
                if populous_flag and len(df_process) > 0:
                    df = pd.concat([df,df_process])

                # Send email
                process_output_filename = f"{process}-actioned_drivers-{DATE_EMAIL.strftime(format='%Y%m%d')}.csv"
                df_process[['uuid', 'country_name']].drop_duplicates().to_csv(process_output_filename, index=False)  # Attachment
                
                process_name = data_params[process]["process_name"]
                to_list_email = data_params[process]["owners"]
                len_df = len(df_process.uuid.unique())
                count_cl = len(df_process[df_process['country_name'] == 'Chile'].uuid.unique())
                count_ar = len(df_process[df_process['country_name'] == 'Argentina'].uuid.unique())
                count_py = len(df_process[df_process['country_name'] == 'Paraguay'].uuid.unique())
                count_uy = len(df_process[df_process['country_name'] == 'Uruguay'].uuid.unique())
                if (len_df > 0):
                    send_email(subj_email_str=SUBJECT_EMAIL.format(process_name=process_name,
                                                                len_df=len_df,
                                                                date_email=DATE_EMAIL.strftime(format='%Y/%m/%d')),
                            from_email_str=FROM_EMAIL,
                            to_email_list_str=to_list_email,
                            body_email_str=BODY_EMAIL.format(process_name=process_name,
                                                            len_df=len_df,
                                                            count_cl=count_cl,
                                                            count_ar=count_ar,
                                                            count_py=count_py,
                                                            count_uy=count_uy),
                            filenames_list_str=[process_output_filename])
                
                if os.path.exists(process_output_filename):
                    os.remove(process_output_filename) # remove cache file
            else:
                print('Process out of cadency!')
                print()
        except:
            print("ERROR!")
            # Error logger
            with open("logger.txt", "a") as file_object:
                file_object.write(f"\n{process}-{datetime.now().strftime(format='%Y/%m/%d, %H:%M:%S')} - ERROR!")

    # Export data
    df.to_csv('actioned_drivers.csv', index=False)

    with open('params.json', 'w') as outfile:
        json.dump(data_params, outfile)

    # Execute tagger.py in Python2
    os.system("/dsw/snapshots/snapshot_dsw_default_jupyter/python2/bin/python soco_populator-tagger.py")