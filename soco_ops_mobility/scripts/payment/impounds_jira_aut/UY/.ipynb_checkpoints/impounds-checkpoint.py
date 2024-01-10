from __future__ import print_function
import pickle
import os.path
from pandas.io.excel import ExcelWriter
import pandas as pd
import datetime
import numpy as np
import sys
# package used to query jira info
sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/ARG')
from modules.queryBuilder import QueryBuilder
import glob
import pypostmaster


from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email.mime.image import MIMEImage

import traceback
import smtplib
import email.encoders 

# define email variables
DATE_EMAIL = datetime.datetime.now().strftime(format='%Y/%m/%d')
#DATE_FILE = DATE_EMAIL.replace('/','')
TO_LIST =['avignau@uber.com', 'elifrias@uber.com', 'daniela.monje@uber.com', 'delfina.louzao@uber.com', 'fprada@uber.com', 'florencia@uber.com', 'pmartino@uber.com', 'jmarseillan@uber.com', 'lgostuski@uber.com', 'sdelcampo@uber.com', 'martinalew@uber.com', 'daniela.castillo@uber.com', 'mtala@uber.com', 'rbarrientos@uber.com','alfonso.bron@uber.com','edirocco@uber.com'] 
#TO_LIST = ['mtala@uber.com']
FROM_EMAIL='mtala@uber.com'
SUBJECT = '[UY - Impounds Automation] Weekly Report Impounds Uruguay - {}'.format(DATE_EMAIL) 

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# The ID and range of a sample spreadsheet.
SAMPLE_SPREADSHEET_ID = '12Wm5FkfaX9EfYUIbks24xokxQ7ORIHHBjoypvBpK3kg'
SAMPLE_RANGE_NAME = 'DB'
SAMPLE_RANGE_NAME_CHARTS = 'Charts'
SAMPLE_RANGE_NAME_CHARTS_2 = 'Charts2'
SAMPLE_RANGE_NAME_DRIVERS = 'Drivers City'
SAMPLE_RANGE_NAME_PAYMENTS= 'Paymentts'

# define global variables
qb = QueryBuilder(consumer_name="soco_ops", interactive=True)
DATE_EMAIL = datetime.date.today().strftime(format="%Y/%m/%d")
DATE_FILE = DATE_EMAIL.replace('/','')
base_path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut'
date_today = datetime.datetime.now().strftime(format='%Y-%m-%d')
date_l4w =  (datetime.datetime.now() - datetime.timedelta(days=( 28 + datetime.datetime.now().weekday() ))).strftime(format='%Y-%m-%d')   # monday last 4 weeks
date_l49w =  (datetime.datetime.now() - datetime.timedelta(days=( 343 + datetime.datetime.now().weekday() ))).strftime(format='%Y-%m-%d')   # monday last 4 weeks

# Auxiliary Methods

def clear(sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
    body = {}
    return sheet.values().clear(spreadsheetId=SAMPLE_SPREADSHEET_ID, range=SAMPLE_RANGE_NAME, body=body).execute()

def update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
    body = {
        'values': values
    }
    #print(body)
    result = sheet.values().update(
    spreadsheetId=SAMPLE_SPREADSHEET_ID, range=SAMPLE_RANGE_NAME, valueInputOption='USER_ENTERED', body=body).execute()
    if str(result.get('updatedCells')) != '0':
        return True
    return False

def extract_month(datestr):
    datestr = datestr.replace('.000', '')
    date = datetime.datetime.strptime(datestr, '%Y-%m-%d %H:%M:%S')
    return date.strftime("%m")
        
def parse_date(datestr):
    #date_lw = datetime.datetime.now() - datetime.timedelta(days=7)
    date_lw = (datetime.datetime.now() - datetime.timedelta(days=( 7 + datetime.datetime.now().weekday() ))) #monday last week
    datestr = datestr.replace('.000', '')
    #print(date_lw)
    try:
        return datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p').date() >= date_lw.date()
    except: 
        return datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S').date() >= date_lw.date()

def update_values_df(df, payments=False):
    values = [[el for el in df.keys()]]
    for el in df.values:
        values_df = el.tolist()
        if not payments:
            if values_df[10] == "" or values_df[10] is None:
                values_df[10] = extract_uuid(str(values_df[8]))
            if values_df[11] == "" or values_df[11] is None:
                values_df[11] = extract_uuid(str(values_df[9]))
        else:
            if values_df[6] == "" or values_df[6] is None:
                values_df[6] = extract_month(values_df[1])
        values.append(values_df)
    return values

def extract_uuid(url):
    if len(url.split('/')[-1]) < 35:
        if len(url.split('/')) > 1:
            return url.split('/')[-2]
        else:
            return ''
    return url.split('/')[-1]

def get_trip_uuid(driver_uuid, create_datestr):
    print('Getting Trip UUID from driver and creation date..')
    create_datestr = create_datestr.replace('.000', '')
    try:
        create_date = datetime.datetime.strptime(create_datestr, '%d/%b/%y %I:%M %p')
    except: 
        create_date = datetime.datetime.strptime(create_datestr, '%Y-%m-%dT%H:%M:%S')
    create_date = create_date.strftime(format='%Y-%m-%d')
    params = { 
                'driver_uuid': "'" + driver_uuid + "'",
                'create_date':  "'" + create_date + "'",}
    #print(params)
    df_trip_uuid =  qb.execute_query_from_report_with_params(report_id_str="ssuu6N1A5", params=params)
    if len(df_trip_uuid):
        #print(df_trip_uuid['trip_uuid'][0])
        return df_trip_uuid['trip_uuid'][0]
    else:
        return ''

def get_driver_city(df_drivers, driver_uuid):
    try: 
        return df_drivers.loc[df_drivers['driver_uuid'] == driver_uuid, 'city_name'].iloc[0]
    except:
        print('City from Driver {} not found by query..'.format(driver_uuid))
        return '' 

def get_cost_issue(df_payments, folio_nr):
    try: 
        return df_payments.loc[df_payments['descr'].str.contains(folio_nr), 'amount_local'].iloc[0]
    except:
        print('Cost for issue SAFE-{} not found by query..'.format(folio_nr))
        return '' 

def get_week_num(datestr):
    datestr = datestr.replace('.000', '')
    try:
        date = datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p')
    except: 
        date = datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S')
    return date.isocalendar()[1]

def get_month_num(datestr):
    datestr = datestr.replace('.000', '')
    try:
        date = datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p')
    except: 
        date = datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S')
    return date.strftime("%m")

def get_week_datestr(datestr):
    datestr = datestr.replace('.000', '')
    try:
        date = datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p')
    except: 
        date = datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S')
    return (date - datetime.timedelta(days=date.weekday())).strftime(format='%d/%B')

def main():

    # Authentication to Google Spreadsheets API
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists(base_path + '/ARG/token.json'):
        creds = Credentials.from_authorized_user_file(base_path + '/ARG/token.json', SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                base_path + '/ARG/credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open(base_path + '/ARG/token.json', 'w') as token:
            token.write(creds.to_json())

    try:
        
        service = build('sheets', 'v4', credentials=creds)

        
        # Call the Sheets API DB sheet
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    range=SAMPLE_RANGE_NAME).execute()
        values = result.get('values', [])

        if not values:
            print('No data found.')
            return
        
        # 1. Get Spreadsheet data in a pandas DataFrame
        columns = values[0]
        df = pd.DataFrame(values[1:], columns=values[0])
        
        
        # 1.1 Remove repeated Issues
        df = df.drop_duplicates(subset='Issue key', keep='first', inplace=False).reset_index(drop=True)
        values = update_values_df(df)

        
        # 2. Open csv with last 4 weeks data (maybe change to 1 week) in new pandas DataFrame
        df_new = None
        for fpath in glob.glob(base_path + '/UY/Jira {}*.csv'.format(date_today)):
            print(base_path + '/UY/Jira {}*.csv'.format(date_today))
            df_new = pd.read_csv(fpath) 
        if df_new is None:
            print('No new Issues data found.')
            exit()

        # 3. Add new Issues DB Sheet in Spreadsheet
        # 3.1 Clear data
        clear( sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME)
        # 3.2 Add all data
        counter_rows = 0
        new_drivers = []
        new_issues = []
        for i, row in df_new.iterrows():
            driver_uuid = extract_uuid(str(row['Custom field (Driver Tools Link)'])) if str(row['Custom field (Driver Tools Link)']).lower() != 'nan' else ''
            trip_uuid = extract_uuid(str(row['Custom field (Trip Link)'])) if str(row['Custom field (Trip Link)']).lower() != 'nan' else get_trip_uuid(extract_uuid(str(row['Custom field (Driver Tools Link)'])), row['Created'].replace('+0000', ''))
            new_drivers.append(driver_uuid)
            new_issues.append(row['Issue key'])
            
            if row['Issue key'] not in list(df['Issue key']): # and str(row['Custom field (Driver Tools Link)']).lower() != 'nan' and str(row['Custom field (Trip Link)']).lower() != 'nan' 
                counter_rows += 1
                print('Adding issue {} to Spreadsheet'.format(row['Issue key'] ))
                add_row = [row['Issue key'], 
                            row['Status'], 
                            row['Issue Type'], 
                            row['Created'].replace('+0000', ''), 
                            "", # Week numb
                            "", #month 
                            "", #week
                            row['Custom field (Driver Name)'] if str(row['Custom field (Driver Name)']).lower() != 'nan' else '', 
                            row['Custom field (Trip Link)'] if str(row['Custom field (Trip Link)']).lower() != 'nan' else '', 
                            row['Custom field (Driver Tools Link)'] if str(row['Custom field (Driver Tools Link)']).lower() != 'nan' else '', 
                            trip_uuid, #trip uuid
                            driver_uuid , #driver_uuid
                            "", #city
                            ""] # cost 
                values.append(add_row)
                df = df.append({columns[i]:add_row[i] for i in range(len(columns))}, ignore_index=True)
            else:
                print('{} is already in Spreadsheet.. '.format(row['Issue key'] ))

                #if row['Status'] != df.loc[df['Issue key'] == row['Issue key'], 'Status'].iloc[0]: # Ver si saltar
                for i, line in enumerate(values):
                    if line[0] == row['Issue key'] and line[1] != row['Status']:
                        print('Updating status for Issue {}'.format(row['Issue key'] ))
                        print('From Status {} to {}'.format(values[i][1], row['Status']))
                        values[i][1] = row['Status']
                
        
        if update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
            print('\nAll {} issues added correctly.'.format(counter_rows))
        else:
            print('Error adding issues to Spreadsheet.')

        
        # 5. Update column City Names to Spreadsheet Drivers City
        # 5.1 Call the Sheets API Drivers City sheet
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    range=SAMPLE_RANGE_NAME_DRIVERS).execute()
        values_drivers = result.get('values', [])

        if not values_drivers:
            print('No data found for drivers.')
            return
        
        # 5.2 Get Driver City Spreadsheet data in a pandas DataFrame
        df_drivers = pd.DataFrame(values_drivers[1:], columns=values_drivers[0])

        
        # 4. Run the Query using the extracted driver_uuids to get Cities Names
        if new_drivers:
            params = { 
                        'list_drivers_uuids': '(' + ','.join(["'" + uuid + "'" for uuid in new_drivers]) + ')' 
                        } 
            df_cities =  qb.execute_query_from_report_with_params(report_id_str="4zOlcew6l", params=params)

            print('\nUpdate column with Cities Names..\n')
        
            for i, row in df_cities.iterrows():
                if row['driver_uuid'] not in list(df_drivers['driver_uuid']):
                    print('Adding Driver {} to Spreadsheet.'.format(row['driver_uuid']))
                    add_row = [row['driver_uuid'], 
                                row['signup_city_id'], 
                                row['city_name']]
                    if 'driver_uuid' not in add_row:
                        values_drivers.append(add_row)
                        print('Driver {} added to Spreadsheet.'.format(row['driver_uuid']))
                        df_drivers = df_drivers.append({values_drivers[0][i]:add_row[i] for i in range(len(values_drivers[0]))}, ignore_index=True)
                else:
                    print('Driver {} already present in Spreadsheet.'.format(row['driver_uuid']))
            if update(values_drivers, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME_DRIVERS):
                print('Driver Cities updated in Spreadsheet correctly.')
            else:
                print('Error adding drivers cities to Spreadsheet.')
            
        # 5.3 Update columns City, Week num, month and Week in DB Sheet
        for line in values[1:]:
            # Week num
            if line[4] is None or line[4] == "":
                line[4] = get_week_num(line[3])
            # month
            if line[5] is None or line[5] == "":
                line[5] = get_month_num(line[3])
            # Week
            if line[6] is None or line[6] == "":
                line[6] = get_week_datestr(line[3])
            # City
            if line[12] is None or line[12] == "":
                line[12] = get_driver_city(df_drivers, line[11])
                
        
        if update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
            print('Columns City, Week num, month and Week updated in Spreadsheet correctly.')
        else:
            print('Error updating columns City, Week num, month and Week in Spreadsheet')

        # 6. Update Payment sheet (for last 4 weeks)
        # 6.1 Call the Sheets API Payment sheet
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    range=SAMPLE_RANGE_NAME_PAYMENTS).execute()
        values_payments = result.get('values', [])

        if not values_payments:
            print('No data found for payments.')
            return
        
        # 6.2 Get Payments Spreadsheet data in a pandas DataFrame
        columns_payment = values_payments[0][:7]
        df_payments = pd.DataFrame([value[:7] for value in values_payments[1:]], columns=columns_payment)

        # 6.3 Remove repeated Payments
        df_payments = df_payments.drop_duplicates(subset='descr', keep='first', inplace=False).reset_index(drop=True)
        #values_payments = update_values_df(df_payments, True)
        
        # 3. Add new Payments in Spreadsheet
        # 3.1 Clear data
        clear( sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME_PAYMENTS)
        if new_drivers:
            # 6.4 Run the Query for new payments
            params = { 
                        'folios_numbers': "'" + '|'.join([''.join(char for char in issue if char.isdigit()) for issue in df['Issue key'] if issue]) + "'",
                        'driver_uuids_list': '(' + ','.join(["'" + uuid + "'" for uuid in df['driver_uuid'] if uuid ]) + ')',
                        'payment_start': date_l49w,
                        'payment_end': date_today }
            #print(params)
            df_payments_new =  qb.execute_query_from_report_with_params(report_id_str="b4QSiloml", params=params)
            
            
            
            for i, row in df_payments_new.iterrows():
                #print(list(row.values))
                #print([list(r.values) for i,r in df_payments.iterrows()])
                #print(list(row.values) in [list(r.values) for i,r in df_payments.iterrows()])
                
                # check if row is already present in Payments sheet
                if row['descr'] not in list(df_payments['descr']): #list(row.values) not in [list(r.values) for i,r in df_payments.iterrows()]:
                    print('Adding Payment with descr {} to Spreadsheet.'.format(row['descr']))
                    add_row = list(row.values) + list('')
                    #values_payments.append(add_row)
                    new_data = {columns_payment[i]:add_row[i] for i in range(len(columns_payment)-1)}
                    new_data['month'] = ''
                    df_payments = df_payments.append(new_data, ignore_index=True)
                else:
                    print('Payment with descr {} already present in Spreadsheet.'.format(row['descr']))

            values_payments = update_values_df(df_payments, True)
             # 6.5 Update Payments Sheet
            if update(values_payments, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME_PAYMENTS):
                print('Payments updated in Spreadsheet correctly.')
            else:
                print('Error adding Payments to Spreadsheet.')

        # 6.6 Update column Cost in DB Sheet
        for line in values[1:]:
            if line[13] is None or line[13] == "" or line[13] == '#N/A':
                # get Issue by descr (Folio number)
                folio_nr = ''.join(char for char in line[0] if char.isdigit())
                line[13] = get_cost_issue(df_payments, folio_nr)
        
        if update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
            print('Cost Column updated in Spreadsheet correctly.')
        else:
            print('Error updating Cost column in Spreadsheet')


        '''
        ###### TO DELETE ########
         # 5.1 Call the Sheets API Drivers City sheet
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    range=SAMPLE_RANGE_NAME_DRIVERS).execute()
        values_drivers = result.get('values', [])

        if not values_drivers:
            print('No data found for drivers.')
            return
        
        # 5.2 Get Driver City Spreadsheet data in a pandas DataFrame
        df_drivers = pd.DataFrame(values_drivers[1:], columns=values_drivers[0])
        ###### TO DELETE ########
        '''
        # 7.1 Read Spreadsheet DB again
        # Call the Sheets API DB sheet
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    range=SAMPLE_RANGE_NAME).execute()
        values = result.get('values', [])

        if not values:
            print('No data found.')
            return
        
        # 7.2. Get Spreadsheet data in a pandas DataFrame
        columns = values[0]
        df = pd.DataFrame(values[1:], columns=values[0])

        # 7.3 Read Spreadsheet Charts and Charts 2
        # Call the Sheets API sheet
        #sheet = service.spreadsheets()
        #result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    #range=SAMPLE_RANGE_NAME_CHARTS).execute()

            
        #values = result.get('values', [])

        if not values:
            print('No data found.')
            return

        mailer_dict_old = {}
        mailer_dict = {}
        cities = set(city for city in df['City'])
        status = set(status for status in df['Status'])
        cities_ids = set(city_id for city_id in df_drivers['signup_city_id'])
        
        city_info = {row[1]['city_name']:row[1]['signup_city_id'] for row in df_drivers.iterrows()}
        df['New'] = df.apply(lambda x: parse_date(x['Created']), axis=1)
        #print(df['New'])

        
        # 7.3 Get CSVs geoloc data by city
        params = { 
                    'trip_ids': '(' + ','.join(["'" + uuid + "'" for uuid in df['trip_uuid'] if uuid is not None]) + ')' 
                    #, 'city_id': str(city_info[city]) #optional
                }
        df_geo_city =  qb.execute_query_from_report_with_params(report_id_str="fEtEHa0K5", params=params)
        df_geo_city.to_csv('/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/UY/data/df_geo_city.csv', index = False)

        if not os.path.exists(base_path + '/UY/geo_data/Total Uruguay {}.csv'.format( date_today)):
            df_geo_country = pd.merge(left=df[['Issue key', 'trip_uuid']], right=df_geo_city,
                   left_on=['trip_uuid'], right_on=['uuid'], how='inner').reindex(columns=['Issue key', 'datestr', 'trip_uuid', 'dropoff_lat', 'dropoff_lng'])
            df_geo_country[['Issue key', 'datestr', 'trip_uuid', 'dropoff_lat', 'dropoff_lng']].to_csv(base_path + '/UY/geo_data/Total Uruguay {}.csv'.format(date_today), index= False)
         

        # Uncomment for 2 ex
        #df_geo_city = pd.read_csv('/home/fhohlberg/fhohlberg_nfs/impounds_jira_aut/UY/data/df_geo_city.csv')
        for city in cities:
            print('CITY')
            print(city)
            if df[(df['City'] == city)]['Issue key'].nunique() > 0 and city:
                mailer_dict_old[city] = [
                                        df[(df['City'] == city)]['Issue key'].nunique(), 
                                        df[(df['City'] == city) ].driver_uuid.nunique(), 
                                        df[(df['City'] == city) & (df['New'] == True)]['Issue key'].nunique(),
                                        df[(df['City'] == city) & (df['New'] == True)].driver_uuid.nunique()
                                        ]
                for st in status:
                    if not len(df[(df['City'] == city) & (df['Status'] == st) ]['Issue key']):    
                        print('No match {} with status {} last week'.format(city, st))
                        continue
                    mailer_dict[st] = [
                                        df[(df['City'] == city) & (df['Status'] == st)]['Issue key'].nunique(), 
                                        df[(df['City'] == city) & (df['Status'] == st)].driver_uuid.nunique()] #,
                                        #df[(df['City'] == city) & (df['Status'] == st)  & (df['New'] == True)]['Issue key'].nunique(),
                                        #df[(df['City'] == city) & (df['Status'] == st) & (df['New'] == True)].driver_uuid.nunique()]
                mailer_dict_old[city].append(mailer_dict)
                mailer_dict = {}
            
                                    

            if os.path.exists(base_path + '/UY/geo_data/{} {}.csv'.format(city, date_today)):
                continue
            try:
                #df_geo_city1 = df_geo_city[df_geo_city['city_id'] != ' ']
                df_geo_city2 = df_geo_city[df_geo_city['city_id'] == int(city_info[city])]
                df_geo_city3 = pd.merge(left=df[['Issue key', 'trip_uuid']], right=df_geo_city2,
                    left_on=['trip_uuid'], right_on=['uuid'], how='inner').reindex(columns=['Issue key', 'datestr', 'trip_uuid', 'dropoff_lat', 'dropoff_lng'])
                df_geo_city3[['Issue key', 'datestr', 'trip_uuid', 'dropoff_lat', 'dropoff_lng']].to_csv(base_path + '/UY/geo_data/{} {}.csv'.format(city, date_today), index= False)
            
                
            except:
                pass

        # 7.4 Summary Email Send
        print(mailer_dict_old)
        BODY_START = '''\
<html>
    <head></head>
    <body>
        Hola Equipo,
        <br>
        Les comparto un resumen semanal de impounds en Uruguay: 
        <br>
        <br>
'''

        BODY_INFO = ''
        for (city, info_old) in sorted(mailer_dict_old.items()):
            #for (city_status, info) in sorted(mailer_dict.items()):
                BODY_INFO += '\n      <b>' + city + ' </b><br>'
                BODY_INFO += '\n        <br>Last week impounds: ' + '<b>' + str(info_old[2]) + '</b>'
                BODY_INFO += '\n        <br>Last week drivers with impounds: ' + '<b>' + str(info_old[3]) + '</b>'
                BODY_INFO += '\n        <br>Total 2022 and 2023 impounds: ' + '<b>' + str(info_old[0]) + '</b>'
                BODY_INFO += '\n        <br>Total 2022 and 2023 drivers with impounds: ' + '<b>' + str(info_old[1]) + '</b>'
                status_info = info_old[4]
                if status_info:
                    BODY_INFO += '\n        <br>----------------------------------------------------</b>'
                    for (status, st_values) in status_info.items():
                        BODY_INFO += '\n        <br>Total impounds status <i>' + status + ': </i>' + '<b>' + str(st_values[0]) + '</b>'
                BODY_INFO += '\n        <br><br><br>\n'

        BODY_END = '''
    Graficos actualizados semanales y mensuales, de cantidad de multas por ciudad y pagos:
    <br>
    <a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vQBeFAJrIUQdx9-w7rNzvcwv5bufSb-nX5Cq2Gw3-BgtrgRBjkAvsadvdU1XBwsra2LthoJtrcUeVvf/pubchart?oid=1866997319&format=interactive" > Impounds by City WoW</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vQBeFAJrIUQdx9-w7rNzvcwv5bufSb-nX5Cq2Gw3-BgtrgRBjkAvsadvdU1XBwsra2LthoJtrcUeVvf/pubchart?oid=1989623627&format=interactive" > Impounds by City MoM</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vQBeFAJrIUQdx9-w7rNzvcwv5bufSb-nX5Cq2Gw3-BgtrgRBjkAvsadvdU1XBwsra2LthoJtrcUeVvf/pubchart?oid=1218707726&format=interactive" > Impounds Payments by City WoW</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vQBeFAJrIUQdx9-w7rNzvcwv5bufSb-nX5Cq2Gw3-BgtrgRBjkAvsadvdU1XBwsra2LthoJtrcUeVvf/pubchart?oid=1608522902&format=interactive" > Impounds Payments by City MoM</a>
    <br>
    Para mas detalles ver: <a href="https://docs.google.com/spreadsheets/d/12Wm5FkfaX9EfYUIbks24xokxQ7ORIHHBjoypvBpK3kg/edit?usp=sharing">UY - Impounds 2022</a>
    <br>
    <br>
    Tambien encuentren adjuntos los CSVs de geolocalizacion de impounds por ciudad, para el mapeo en <a href="https://voyager.uberinternal.com/">Voyager</a>.
    <br>
    <br>
    <br>
    Saludos y muchas gracias,
    <br>
    ______
    <br>
    Nota: Este mail se genera al ejecutarse el script semanalmente. <br>
    Cualquier consulta o feedback muy atenta a sus comentarios.
    </body>
</html>

        '''

        EMAIL_BODY = BODY_START + BODY_INFO + BODY_END
        print(EMAIL_BODY)
        filenames_attached = [base_path + '/UY/geo_data/{} {}.csv'.format(city, date_today) for city in cities if city]
        filenames_attached.append(base_path + '/UY/geo_data/Total Uruguay {}.csv'.format(date_today))
        print(filenames_attached)
        sendEmail(SUBJECT, EMAIL_BODY, filenames_attached) 
        print('Email sent.')
        
    except HttpError as err:
        print(err)
'''
def sendEmail(subj, body, filenames):
    # Subject and From
    msg = MIMEMultipart()
    msg['Subject'] = subj
    msg['From'] = FROM_EMAIL
    msg['To'] = ", ".join(TO_LIST)  # List of people to send


    #get all the attachments
    for file in filenames:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(open(file, 'rb').read())
        email.encoders.encode_base64(part)
        file_name = file.split('/')[-1]
        part.add_header('Content-Disposition', 'attachment; filename="%s"' % file_name)
        msg.attach(part)
    
    
    ## Consolidation for Send
    msg.attach(MIMEText(body, 'html'))
    s = smtplib.SMTP('localhost')
    s.sendmail(FROM_EMAIL, TO_LIST, msg.as_string())
    s.quit()
'''

def sendEmail(subj, body, filenames, cc=[], bcc=[]):
    # create helper object of the MailHelper class
    helper = pypostmaster.MailHelper()  
    for to_addr in TO_LIST:
        # send the email
        helper.sendmail(FROM_EMAIL, to_addr, subj, body, cc, bcc, filenames)


if __name__ == '__main__':
    main()

