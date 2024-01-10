# coding=utf-8
from __future__ import print_function
import pickle
import os.path
from pandas.io.excel import ExcelWriter
import pandas as pd
import datetime
import numpy as np
from modules.queryBuilder import QueryBuilder
import glob
import pypostmaster
import time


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
DATE_FILE = DATE_EMAIL.replace('/', '')
TO_LIST =['avignau@uber.com', 'fprada-all-staff@uber.com', 'crodop@uber.com', 'daniela.castillo@uber.com', 'layquin@uber.com','daniela.monje@uber.com','mtala@uber.com','rbarrientos@uber.com','enzo.napoli@uber.com','edirocco@uber.com']
#TO_LIST = ['mtala@uber.com']
FROM_EMAIL = 'mtala@uber.com'
SUBJECT = '[CL - Impounds Automation] Weekly Report Impounds Chile - {}'.format(DATE_EMAIL)

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

# The ID and range of a sample spreadsheet.
SAMPLE_SPREADSHEET_ID = '1R-RAg6IW8X4F_i3q8O3lJjSefHwU2z1VuGvMWWv4Rrs'
SAMPLE_RANGE_NAME = 'DB'
SAMPLE_RANGE_NAME_CHARTS = 'Charts'
SAMPLE_RANGE_NAME_CHARTS_2 = 'Charts2'
SAMPLE_RANGE_NAME_DRIVERS = 'Drivers City'
SAMPLE_RANGE_NAME_PAYMENTS = 'Paymentts'

# define global variables
qb = QueryBuilder(consumer_name="soco_ops", interactive=True)
DATE_EMAIL = datetime.date.today().strftime(format="%Y/%m/%d")
DATE_FILE = DATE_EMAIL.replace('/', '')
base_path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/CL'

date_today = datetime.datetime.now().strftime(format='%Y-%m-%d')
date_l4w = (datetime.datetime.now() - datetime.timedelta(days=(28 +
            datetime.datetime.now().weekday()))).strftime(format='%Y-%m-%d')   # monday last 4 weeks

# Auxiliary Methods


def clear(sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
    body = {}
    return sheet.values().clear(spreadsheetId=SAMPLE_SPREADSHEET_ID, range=SAMPLE_RANGE_NAME, body=body).execute()


def update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
    body = {
        'values': values
    }
    print(body)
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
    # date_lw = datetime.datetime.now() - datetime.timedelta(days=7)
    date_lw = (datetime.datetime.now() - datetime.timedelta(days=(7 +
               datetime.datetime.now().weekday())))  # monday last week
    datestr = datestr.replace('.000', '')
    # print(date_lw)

    try:
        return datetime.datetime.strptime(datestr, '%d/%B/%y %I:%M %p').date() >= date_lw.date()
    except:
        try:
            return datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p').date() >= date_lw.date()
        except:
            try:
                return datetime.datetime.strptime(datestr, '%Y-%m-%d %H:%M:%S').date() >= date_lw.date()
            except:
                try:
                    return datetime.datetime.strptime(datestr, '%m-%d-%Y %H:%M:%S').date() >= date_lw.date()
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
            uuid = url.split('/')[-2]
            if len(uuid) and not uuid[-1].isalnum():
                print('UUID NOT ALNUM: ' + uuid)
                uuid = uuid[:-1]
                print('UUID NEW: ' + uuid)
            return uuid
        else:
            return ''
    uuid = url.split('/')[-1]
    if len(uuid) and not uuid[-1].isalnum():
        print('UUID NOT ALNUM: ' + uuid)
        uuid = uuid[:-1]
        print('UUID NEW: ' + uuid)
    return uuid


def extract_uuid_ticket(url):
    if 'driver' in url:
        if len(url.split('/')) > 2:
            return url.split('/')[-3]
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
        create_date = datetime.datetime.strptime(
            create_datestr, '%d/%b/%y %I:%M %p')
    except:
        create_date = datetime.datetime.strptime(
            create_datestr, '%Y-%m-%dT%H:%M:%S')
    create_date = create_date.strftime(format='%Y-%m-%d')
    params = {
        'driver_uuid': "'" + driver_uuid + "'",
        'create_date':  "'" + create_date + "'", }
    # print(params)
    if os.path.exists(f"/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/CL/df_trip_uuid_{driver_uuid}_{create_date}.csv"):
        df_trip_uuid = pd.read_csv(f"/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/CL/df_trip_uuid_{driver_uuid}_{create_date}.csv")
    else:
        df_trip_uuid =  qb.execute_query_from_report_with_params(report_id_str="ssuu6N1A5", params=params)
        df_trip_uuid.to_csv(f"/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/CL/df_trip_uuid_{driver_uuid}_{create_date}.csv")

    if len(df_trip_uuid):
        print(df_trip_uuid['trip_uuid'][0])
        trip_uuid = df_trip_uuid['trip_uuid'][0]
        if len(trip_uuid) and not trip_uuid[-1].isalnum():
            print('TRIP NOT ALNUM: ' + trip_uuid)
            trip_uuid = trip_uuid[:-1]
            print('TRIP NEW: ' + trip_uuid)
        return trip_uuid
    else:
        return ''


def get_weekly_gb_per_city(country_name):
    print("get_weekly_gb_per_city")
    params = {
        'country_name': country_name}
    weekly_gb_per_city = qb.execute_query_from_report_with_params(
        report_id_str="6DRz2kabL", params=params)
    weekly_gb_per_city_df = pd.DataFrame(weekly_gb_per_city)
    return weekly_gb_per_city_df


def get_driver_city(df_drivers, driver_uuid):
    try:
        return df_drivers.loc[df_drivers['driver_uuid'] == driver_uuid, 'city_name'].iloc[0]
    except:
        print('City from Driver {} not found by query..'.format(driver_uuid))
        return ''


def get_trip_geo_req(df_geos, trip_uuid):
    try:
        geo_req = df_geos.loc[df_geos['uuid'] ==
                              trip_uuid, 'geo_request'].iloc[0].split('_')[-1]
        return geo_req
    except:
        print('Geos Req from Trip {} not found by query..'.format(trip_uuid))
        return ''


def get_trip_geo_drop(df_geos, trip_uuid):
    try:
        geo_drop = df_geos.loc[df_geos['uuid'] ==
                               trip_uuid, 'geo_drop'].iloc[0].split('_')[-1]
        return geo_drop
    except:
        print('Geos Drop from Trip {} not found by query..'.format(trip_uuid))
        return ''


def get_cost_issue(df_payments, folio_nr, driver_uuid):
    try:
        if folio_nr != '':
            print("IF::: EL COSTO ES EL SIGUIENTE")
            print(df_payments.loc[df_payments['descr'].str.contains(folio_nr), 'amount_local'].iloc[0])
            return df_payments.loc[df_payments['descr'].str.contains(folio_nr), 'amount_local'].iloc[0]
        else:
            print("ELSE::: EL COSTO ES EL SIGUIENTE")
            print(df_payments.loc[df_payments['driver_uuid'].str.contains(driver_uuid), 'amount_local'].iloc[0])
            return df_payments.loc[df_payments['driver_uuid'].str.contains(driver_uuid), 'amount_local'].iloc[0]
    except:
        print('Cost for issue with ticket uuid {} not found by query..'.format(folio_nr))
        return ''


def get_week_num(datestr):
    if not datestr:
        return
    try:
        datestr = datestr.replace('.000', '')
        date = datetime.datetime.strptime(datestr, '%d/%B/%y %I:%M %p')
    except:
        try:
            datestr = datestr.replace('.000', '')
            date = datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p')
        except:
            try:
                datestr = datestr.replace('.000', '')
                date = datetime.datetime.strptime(datestr, '%Y-%m-%d %H:%M:%S')
            except:
                datestr = datestr.replace('.000', '')
                date = datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S')
    return date.isocalendar()[1]


def get_month_num(datestr):
    datestr = datestr.replace('.000', '')
    try:
        date = datetime.datetime.strptime(datestr, '%d/%B/%y %I:%M %p')
    except:
        try:
            date = datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p')
        except:
            try:
                date = datetime.datetime.strptime(datestr, '%Y-%m-%d %H:%M:%S')
            except:
                date = datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S')
    return date.strftime("%m")


def get_week_datestr(datestr):
    datestr = datestr.replace('.000', '')

    try:
        date = datetime.datetime.strptime(datestr, '%d/%B/%y %I:%M %p')
    except:
        try:
            date = datetime.datetime.strptime(datestr, '%d/%b/%y %I:%M %p')
        except:
            try:
                date = datetime.datetime.strptime(datestr, '%Y-%m-%d %H:%M:%S')
            except:
                date = datetime.datetime.strptime(datestr, '%Y-%m-%dT%H:%M:%S')
    if get_month_num(datestr) == 12:
        return date - datetime.timedelta(days=365).strftime(format='%d/%B/%y')
    else:
        return (date - datetime.timedelta(days=date.weekday())).strftime(format='%d/%B/%y')


def parse_cost(x):
    try:
        x = x.replace(',', '').replace('$', '')
        return int(x)
    except:
        return 0

def create_table():
    dict = {'Cities': [],
            'Last week impounds': [],
           'Last week drivers with impounds': [],
           'Last week drivers payments': [],
           'Total year impounds': [],
           'Total year drivers with impounds':[],
           'Total year drivers payments': []
           }
    data = pd.DataFrame(dict)
    return data


def modify_folios_numbers(row):
    if '|?tabs=contact:' in row['ticket_uuid']:
        row['ticket_uuid'] = row['ticket_uuid'].replace('|?tabs=contact:', '|tabs?tabs=contact:')
    elif '|tabs?tabs=contact:' in row['ticket_uuid']:
        row['ticket_uuid'] = row['ticket_uuid'].replace('|tabs?tabs=contact:', '|tabs?tabs=contact:')
    else:
        row['ticket_uuid'] = row['ticket_uuid'].replace('|', '|tabs?tabs=contact:')
    return row

def main():

    # Authentication to Google Spreadsheets API
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists(base_path + '/token.json'):
        creds = Credentials.from_authorized_user_file(
            base_path + '/token.json', SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                base_path + '/credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open(base_path + '/token.json', 'w') as token:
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
        # print(values[0])
        columns = values[0]
        df = pd.DataFrame(values[1:], columns=values[0])

        # 1.1 Remove repeated Issues
        df = df.drop_duplicates(
            subset='Issue key', keep='first', inplace=False).reset_index(drop=True)
        values = update_values_df(df)

        # 2. Open csv with last 4 weeks data (maybe change to 1 week) in new pandas DataFrame
        df_new = None
        for fpath in glob.glob(base_path + '/Jira {}*.csv'.format(date_today)):
            print(base_path + '/Jira {}*.csv'.format(date_today))
            df_new = pd.read_csv(fpath)
        if df_new is None:
            print('No new Issues data found.')
            exit()

        # 3. Add new Issues DB Sheet in Spreadsheet
        # 3.1 Clear data
        clear(sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME)

        for (i, row) in df.iterrows():
            if row['trip_uuid'] is not None and len(row['trip_uuid']) and not row['trip_uuid'][-1].isalnum():
                print('TRIP NOT ALNUM: ' + row['trip_uuid'])
                trip_uuid = row['trip_uuid'][:-1]
                df['trip_uuid'][i] = trip_uuid
                print('TRIP NEW: ' + trip_uuid)

        # 3.2 Add all data
        counter_rows = 0
        new_drivers = []
        new_trips = []
        new_issues = []
        for i, row in df_new.iterrows():
            driver_uuid = extract_uuid(str(row['Custom field (Driver Tools Link)'])) if str(
                row['Custom field (Driver Tools Link)']).lower() != 'nan' else ''
            # get_trip_uuid(extract_uuid(str(row['Custom field (Driver Tools Link)'])), row['Created'].replace('+0000', ''))
            trip_uuid = extract_uuid(str(row['Custom field (Trip Link)'])) if str(
                row['Custom field (Trip Link)']).lower() != 'nan' else ''
            ticket_uuid = extract_uuid_ticket(str(row['Custom field (Driver Ticket Link)'])) if str(
                row['Custom field (Driver Ticket Link)']).lower() != 'nan' else ''

            if len(trip_uuid) and not trip_uuid[-1].isalnum():
                print('TRIP NOT ALNUM: ' + trip_uuid)
                trip_uuid = trip_uuid[:-1]
                print('TRIP NEW: ' + trip_uuid)

            new_drivers.append(driver_uuid)
            new_trips.append(trip_uuid)
            new_issues.append(row['Issue key'])

            # and str(row['Custom field (Driver Tools Link)']).lower() != 'nan' and str(row['Custom field (Trip Link)']).lower() != 'nan'
            if row['Issue key'] not in list(df['Issue key']) and str(row['Custom field (Driver Ticket Link)']).lower() != 'nan':
                counter_rows += 1
                print('Adding issue {} to Spreadsheet'.format(
                    row['Issue key']))
                print(
                    '####---###-#-#-##-##-#-#####-#######-###-###---###-######-######-######-#####-######-##-###-#####---##')
                print(row)
                add_row = [row['Issue key'],
                           '',
                           row['Issue Type'],
                           row['Created'].replace('+0000', ''),
                           "",  # Week numb
                           "",  # month
                           "",  # week
                           row['Custom field (Driver Name)'] if str(
                    row['Custom field (Driver Name)']).lower() != 'nan' else '',
                    row['Custom field (Trip Link)'] if str(
                    row['Custom field (Trip Link)']).lower() != 'nan' else '',
                    row['Custom field (Driver Tools Link)'] if str(
                    row['Custom field (Driver Tools Link)']).lower() != 'nan' else '',
                    row['Custom field (Driver Ticket Link)'] if str(
                    row['Custom field (Driver Ticket Link)']).lower() != 'nan' else '',
                    trip_uuid,  # trip uuid
                    driver_uuid,  # driver_uuid
                    ticket_uuid,  # bliss ticket_uuid
                    "",  # city
                    "",  # cost
                    "",  # comuna req
                    ""]  # comuna drop
                values.append(add_row)
                df = df.append({columns[i]: add_row[i]
                               for i in range(len(columns))}, ignore_index=True)
            else:
                print('{} is already in Spreadsheet'.format(row['Issue key']))
        if update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
            print('\nAll {} issues added correctly.'.format(counter_rows))
        else:
            print('Error adding issues to Spreadsheet.')

        # 4. Update column City Names to Spreadsheet Drivers City
        # 4.1 Call the Sheets API Drivers City sheet
        sheet = service.spreadsheets()
        result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
                                    range=SAMPLE_RANGE_NAME_DRIVERS).execute()
        values_drivers = result.get('values', [])

        if not values_drivers:
            print('No data found for drivers.')
            return

        # 4.2 Get Driver City Spreadsheet data in a pandas DataFrame
        df_drivers = pd.DataFrame(
            values_drivers[1:], columns=values_drivers[0])

        # 5. Run the Query using the extracted new driver_uuids to get Cities Names
        if new_drivers:
            params = {
                'list_drivers_uuids': '(' + ','.join(["'" + uuid + "'" for uuid in new_drivers]) + ')'
            }
            df_cities = qb.execute_query_from_report_with_params(
                report_id_str="4zOlcew6l", params=params)

            print('\nUpdate column with Cities Names..\n')

            for i, row in df_cities.iterrows():
                if row['driver_uuid'] not in list(df_drivers['driver_uuid']):
                    print('Adding Driver {} to Spreadsheet.'.format(
                        row['driver_uuid']))
                    add_row = [row['driver_uuid'],
                               row['signup_city_id'],
                               row['city_name']]
                    if 'driver_uuid' not in add_row and str(row['city_name']).lower() != 'nan':
                        values_drivers.append(add_row)
                        print('Driver {} added to Spreadsheet.'.format(
                            row['driver_uuid']))
                        df_drivers = df_drivers.append({values_drivers[0][i]: add_row[i] for i in range(
                            len(values_drivers[0]))}, ignore_index=True)
                else:
                    print('Driver {} already present in Spreadsheet.'.format(
                        row['driver_uuid']))
            if update(values_drivers, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME_DRIVERS):
                print('Driver Cities updated in Spreadsheet correctly.')
            else:
                print('Error adding drivers cities to Spreadsheet.')

        if new_trips:
            params = {
                'list_trips_uuids': '(' + ','.join(["'" + uuid + "'" for uuid in new_trips]) + ')'
            }
            while True:
                try:
                    df_geos = qb.execute_query_from_report_with_params(
                        report_id_str="vyoWvdDtL", params=params)
                    df_geos.to_csv(base_path + '/df_geos.csv')
                    break
                except:
                    time.sleep(60)
            # df_geos = pd.read_csv('/home/fhohlberg/fhohlberg_nfs/impounds_jira_aut/CL/df_geos.csv')
        # 5.1 Update columns City, Week num, month and Week in DB Sheet ans geos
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
            if line[14] is None or line[14] == "":
                line[14] = get_driver_city(df_drivers, line[12])
            # Geo Req
            if line[14] == 'Santiago' and (line[16] is None or line[16] == ""):
                line[16] = get_trip_geo_req(df_geos, line[11])
            # Geo drop
            if line[14] == 'Santiago' and (line[17] is None or line[17] == ""):
                line[17] = get_trip_geo_drop(df_geos, line[11])

        if update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
            print(
                'Columns City, Week num, month, Week and Comunas updated in Spreadsheet correctly.')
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
        df_payments = pd.DataFrame(
            [value[:7] for value in values_payments[1:]], columns=columns_payment)

        # 6.3 Remove repeated Payments
        print(df_payments.columns)

        df_payments = df_payments.drop_duplicates(
            subset='descr', keep='first', inplace=False).reset_index(drop=True)
        # values_payments = update_values_df(df_payments, True)

        # 6.4. Add new Payments in Spreadsheet
        # Clear data
        clear(sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME_PAYMENTS)
        if new_drivers:
            # 6.5 Run the Query for new payments
            df['ticket_uuid'] = df.apply(modify_folios_numbers, axis=1)
            params = {
                'folios_numbers': "'" + '|'.join([issue for issue in df['ticket_uuid'] if issue]) + "'",
                'driver_uuids_list': '(' + ','.join(["'" + uuid + "'" for uuid in df['driver_uuid']]) + ')',
                'payment_start': '2022-01-01',  # date_l4w,
                'payment_end': date_today}
            df_payments_new = qb.execute_query_from_report_with_params(report_id_str="b4QSiloml", params=params)
            for i, row in df_payments_new.iterrows():
                # print(list(row.values))
                # print([list(r.values) for i,r in df_payments.iterrows()])
                # print(list(row.values) in [list(r.values) for i,r in df_payments.iterrows()])

                # check if row is already present in Payments sheet
                # list(row.values) not in [list(r.values) for i,r in df_payments.iterrows()]:
                if row['descr'] not in list(df_payments['descr']):
                    # print('Adding Payment with descr {} to Spreadsheet.'.format(row['descr']))
                    add_row = list(row.values) + list('')
                    # values_payments.append(add_row)
                    new_data = {columns_payment[i]: add_row[i]
                                for i in range(len(columns_payment)-1)}
                    new_data['month'] = ''
                    df_payments = df_payments.append(
                        new_data, ignore_index=True)
                # else:
                    # print('Payment with descr {} already present in Spreadsheet.'.format(row['descr']))

            values_payments = update_values_df(df_payments, True)
            # 6.6 Update Payments Sheet
            if update(values_payments, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME_PAYMENTS):
                print('Payments updated in Spreadsheet correctly.')
            else:
                print('Error adding Payments to Spreadsheet.')

        # 6.7 Update column Cost in DB Sheet
        for line in values[1:]:
            if line[15] is None or line[15] == "" or line[15] == '#N/A':
                # get Issue by ticket id
                
                if (line[13] is not None and line[13] != ""):
                    folio_nr = line[13]
                else:
                    folio_nr = ''
                driver_uuid = line[12]
                line[15] = get_cost_issue(df_payments, folio_nr, driver_uuid)

        if update(values, sheet, SAMPLE_SPREADSHEET_ID, SAMPLE_RANGE_NAME):
            print('Cost Column updated in Spreadsheet correctly.')
        else:
            print('Error updating Cost column in Spreadsheet')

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
        # sheet = service.spreadsheets()
        # result = sheet.values().get(spreadsheetId=SAMPLE_SPREADSHEET_ID,
        # range=SAMPLE_RANGE_NAME_CHARTS).execute()

        # values = result.get('values', [])

        if not values:
            print('No data found.')
            return

        mailer_dict = {}
        cities = set(city for city in df['City'] if city != '' and city)
        cities.add('Chile')
        cities_ids = set(city_id for city_id in df_drivers['signup_city_id'])

        city_info = {row[1]['city_name']: row[1]['signup_city_id']
                     for row in df_drivers.iterrows()}
        df['New'] = df.apply(lambda x: parse_date(x['Created']), axis=1)
        # print(df['New'])

        # 7.3 Get CSVs geoloc data by city
        params = {
            'trip_ids': '(' + ','.join(["'" + uuid + "'" for uuid in df['trip_uuid']]) + ')'
            # , 'city_id': str(city_info[city]) #optional
        }
        df_geo_city = qb.execute_query_from_report_with_params(
            report_id_str="fEtEHa0K5", params=params)
        df_geo_city.to_csv(base_path + '/df_geo_city.csv', index=False)

        # Uncomment for faster ex (2nd time)
        # df_geo_city = pd.read_csv('/home/fhohlberg/fhohlberg_nfs/impounds_jira_aut/CL/df_geo_city.csv')
        get_weekly_gb_per_city_df = get_weekly_gb_per_city('Chile')
        for city in cities:
            if city != 'Chile':
                gb_for_city = get_weekly_gb_per_city_df.loc[ get_weekly_gb_per_city_df['city_name'] == city, 'gross_booking']
                if df[(df['City'] == city) & (df['New'] == True)]['Issue key'].nunique() > 0:
                    # print(df[(df['City'] == city)  & (df['New'] == True)]['Issue key'])
                    payments_lw = 0
                    payments_total = 0

                    for i in df[df['City'] == city]['cost']:
                        cur_cost = parse_cost(i)
                        payments_total += cur_cost
                    for i in df[(df['City'] == city) & (df['New'] == True)]['cost']:
                        cur_cost = parse_cost(i)
                        payments_lw += cur_cost
                    mailer_dict[city] = [df[df['City'] == city]['Issue key'].nunique(),
                                         df[df['City'] ==
                                             city].driver_uuid.nunique(),
                                         df[(df['City'] == city) & (
                                             df['New'] == True)]['Issue key'].nunique(),
                                         df[(df['City'] == city) & (
                                             df['New'] == True)].driver_uuid.nunique(),
                                         payments_total,
                                         payments_lw]

                if os.path.exists(base_path + '/geo_data/{} {}.csv'.format(city, date_today)):
                    continue

                if city in city_info.keys() and city != '' and city:
                    df_geo_city2 = df_geo_city[df_geo_city['city_id'] == int(
                        city_info[city])]
                    df_geo_city3 = pd.merge(left=df[['Issue key', 'trip_uuid']], right=df_geo_city2,
                                            left_on=['trip_uuid'], right_on=['uuid'], how='inner').reindex(columns=['Issue key', 'datestr', 'trip_uuid', 'dropoff_lat', 'dropoff_lng'])
                    df_geo_city3[['Issue key', 'datestr', 'trip_uuid', 'dropoff_lat', 'dropoff_lng']].to_csv(
                        base_path + '/geo_data/{} {}.csv'.format(city, date_today), index=False)

            else:
                payments_lw = 0
                payments_total = 0
                for i in df['cost']:
                    cur_cost = parse_cost(i)
                    payments_total += cur_cost
                for i in df[(df['New'] == True)]['cost']:
                    cur_cost = parse_cost(i)
                    payments_lw += cur_cost
                mailer_dict[city] = [df['Issue key'].nunique(),
                                     df.driver_uuid.nunique(),
                                     df[(df['New'] == True)
                                        ]['Issue key'].nunique(),
                                     df[(df['New'] == True)
                                        ].driver_uuid.nunique(),
                                     payments_total,
                                     payments_lw]

        # 7.4 Summary Email Send
        BODY_START = '''\
<html>
    <head></head>
    <body>
        Hola Equipo,
        <br>
        Les comparto un resumen semanal de impounds en Chile: 
        <br>
        <br>
'''
        BODY_INFO = ''
        for (city, info) in sorted(mailer_dict.items()):
            if city == ' ' or city == '' or not city or city == 'Chile':
                continue
            BODY_INFO += '      <b>' + city + ': </b>'
            BODY_INFO += '\n        <br>Last week impounds: ' + '<b>' + str(info[2]) + '</b>'
            BODY_INFO += '\n        <br>Last week drivers with impounds: ' + '<b>' + str(info[3]) + '</b>'
            BODY_INFO += '\n        <br>Last week drivers payments: ' + '<b>' + "${:,.2f}". format(info[5]).replace('.00', '') + '</b>'
            BODY_INFO += '\n        <br>Total year impounds: ' + '<b>' + str(info[0]) + '</b>'
            BODY_INFO += '\n        <br>Total year drivers with impounds: ' + '<b>' + str(info[1]) + '</b>'
            BODY_INFO += '\n        <br>Total year drivers payments: ' + '<b>' + "${:,.2f}". format(info[4]).replace('.00', '') + '</b>'
            BODY_INFO += '\n        <br><br>\n'
            
        for (city, info) in mailer_dict.items():
            if city == 'Chile':
                
                BODY_INFO += '\n\n      <b>Total: ' + city + '</b>'
                BODY_INFO += '\n        <br>Last week impounds: ' + '<b>' + str(info[2]) + '</b>'
                BODY_INFO += '\n        <br>Last week drivers with impounds: ' + '<b>' + str(info[3]) + '</b>'
                BODY_INFO += '\n        <br>Last week drivers payments: ' + '<b>' + "${:,.2f}". format(info[5]).replace('.00', '') + '</b>'
                BODY_INFO += '\n        <br>Total year impounds: ' + '<b>' + str(info[0]) + '</b>'
                BODY_INFO += '\n        <br>Total year drivers with impounds: ' + '<b>' + str(info[1]) + '</b>'
                BODY_INFO += '\n        <br>Total year drivers payments: ' + '<b>' + "${:,.2f}". format(info[4]).replace('.00', '') + '</b>'
                BODY_INFO += '\n        <br><br>\n'
          
                BODY_INFO += '\n        <br><br><br>\n'
        BODY_END = '''
    Graficos actualizados semanales y mensuales, de cantidad de multas por ciudad, comunas de request y pagos:
    <br>
    <a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=1866997319&format=interactive" > Impounds by City WoW</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=1989623627&format=interactive" > Impounds by City MoM</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=1218707726&format=interactive" > Impounds Payments by City WoW</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=1608522902&format=interactive" > Impounds Payments by City MoM</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=395327349&format=interactive" > Impounds by Comuna Request WoW</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=1541136806&format=interactive" > Impounds by Comuna Request MoM</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=28710562&format=interactive" > Impounds Payments by Comuna Request WoW</a>
    <br><a href="https://docs.google.com/spreadsheets/d/e/2PACX-1vSWShca3W3VKlHra_5B0xRxlV_pqz9txLbLV6rVLAEIy-mPoJo9kmw9h_gAzE05hXv7I9L-I0a3CXsP/pubchart?oid=948140220&format=interactive" > Impounds Payments by Comuna Request MoM</a>
    <br>
    
    Para mas detalles ver: <a href="https://docs.google.com/spreadsheets/d/1R-RAg6IW8X4F_i3q8O3lJjSefHwU2z1VuGvMWWv4Rrs/edit#gid=1452234013">CL - Impounds 2022</a>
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
        # print(EMAIL_BODY)
        sendEmail(SUBJECT, EMAIL_BODY, [base_path + '/geo_data/{} {}.csv'.format(
            city, date_today) for city in cities if city != ' ' and city != 'Chile'])
        print('Email sent.')

    except HttpError as err:
        print(err)


def sendEmail(subj, body, filenames, cc=[], bcc=[]):
    # create helper object of the MailHelper class
    helper = pypostmaster.MailHelper()
    for to_addr in TO_LIST:
        # send the email
        helper.sendmail(FROM_EMAIL, to_addr, subj, body, cc, bcc, filenames)


if __name__ == '__main__':
    main()
