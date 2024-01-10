import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import matplotlib.pyplot as plt
from queryrunner_client import Client
import time
pd.options.display.max_columns = None
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
import smtplib
import email.encoders
import datetime
import traceback
import pypostmaster
import os.path
from scipy import stats
from sklearn.preprocessing import RobustScaler


path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Fraud_RoA | Riders'

def main_script():
    all_riders = run_query()
    add_columns(all_riders)
    distinct_drivers_rate_pc,rate_NOT_active_drivers_per_trip_pc, get_median_distance_pc,get_amount_trips_per_hour_pc,get_median_biggest_price_repetition_pc = get_medians_per_city(all_riders)
    merged_df= merge_info_per_city_with_df(all_riders,distinct_drivers_rate_pc,rate_NOT_active_drivers_per_trip_pc, get_median_distance_pc,get_amount_trips_per_hour_pc,get_median_biggest_price_repetition_pc)
    analyse_data(merged_df)
    data = get_fraudulent_riders(merged_df)
    csv_creations(data)
  
def run_query():
    ldap = 'mtala'
    id_query = '7C3PH7zRv' 
    qr_client = Client(user_email=f'{ldap}@uber.com')
    date_today = datetime.datetime.now().strftime(format='%Y-%m-%d')
    if os.path.exists(f"{path}/data/all_riders/{date_today}.csv"):
        data_riders_df = pd.read_csv(f"{path}/data/all_riders/{date_today}.csv")
    else:
        qr_cursor = qr_client.execute_report(report_id=id_query)
        data_riders_df = pd.DataFrame(qr_cursor.load_data())
        data_riders_df.to_csv(f"{path}/data/all_riders/{date_today}.csv")

    return data_riders_df

def add_columns(df):
    df['total_points'] = np.zeros(len(df))
    df['fraud_rate_distinct_drivers'] = np.zeros(len(df))
    df['fraud_rate_NOT_active_drivers'] = np.zeros(len(df))
    df['fraud_median_distance'] = np.zeros(len(df))
    df['fraud_amount_trips_per_hour'] = np.zeros(len(df))
    df['fraud_biggest_price_repetition'] = np.zeros(len(df))

def get_medians_per_city(df):
    distinct_drivers_rate_per_city_df = get_info_per_city(df,'rate_distinct_drivers', 'median_rate_distinct_drivers_per_city')
    rate_NOT_active_drivers_per_trip_per_city_df = get_info_per_city(df,'rate_trips_with_NOT_active_drivers', 'rate_trips_with_NOT_active_drivers_per_city')
    get_median_distance_per_city_df = get_info_per_city(df,'median_distance_km', 'median_distance_km_per_city')
    get_amount_trips_per_hour_per_city_df = get_info_per_city(df,'max_trips_per_hour', 'median_max_trips_per_hour_per_city')
    get_median_biggest_price_repetition_per_city_df = get_info_per_city(df,'biggest_price_repetition', 'median_biggest_price_repetition_per_city')

    return (distinct_drivers_rate_per_city_df,rate_NOT_active_drivers_per_trip_per_city_df,get_median_distance_per_city_df,get_amount_trips_per_hour_per_city_df,get_median_biggest_price_repetition_per_city_df) 

def get_info_per_city(df, variable, col_name):
    per_city = df.groupby('city_name')[variable].median()
    per_city_df = per_city.reset_index()
    per_city_df.columns = ['city_name', col_name]
    return per_city_df

def merge_info_per_city_with_df(df,distinct_drivers_rate_pc,rate_NOT_active_drivers_per_trip_pc, get_median_distance_pc,get_amount_trips_per_hour_pc,get_median_biggest_price_repetition_pc):
    merged_df_1 = pd.merge(df, distinct_drivers_rate_pc[['city_name', 'median_rate_distinct_drivers_per_city']], on='city_name', how='left')
    merged_df_2 = pd.merge(merged_df_1, rate_NOT_active_drivers_per_trip_pc[['city_name', 'rate_trips_with_NOT_active_drivers_per_city']], on='city_name', how='left')
    merged_df_3 = pd.merge(merged_df_2, get_median_distance_pc[['city_name', 'median_distance_km_per_city']], on='city_name', how='left')
    merged_df_4 = pd.merge(merged_df_3, get_amount_trips_per_hour_pc[['city_name', 'median_max_trips_per_hour_per_city']], on='city_name', how='left')
    merged_df = pd.merge(merged_df_4, get_median_biggest_price_repetition_pc[['city_name', 'median_biggest_price_repetition_per_city']], on='city_name', how='left')
    return merged_df

def analyse_data(df):
    rate_distinct_drivers(df)
    rate_NOT_active_drivers(df)
    median_distance(df)
    amount_trips_per_hour(df)
    consecutive_prices(df)

def rate_distinct_drivers(df):
    factor= 0.7
    cond1 = (df['rate_distinct_drivers'] < df['median_rate_distinct_drivers_per_city']*factor) 
    df.loc[cond1, 'total_points'] += 12
    df.loc[cond1, 'fraud_rate_distinct_drivers'] += 12

def rate_NOT_active_drivers(df):
    factor= 0.35
    #cond1 =  (df['rate_trips_with_NOT_active_drivers'] > df['rate_trips_with_NOT_active_drivers_per_city']+factor)  pq el rate es 0 entonces si multiplico no da nada
    cond1 =  (df['rate_trips_with_NOT_active_drivers'] >factor) 
    df.loc[cond1, 'total_points'] += 12
    df.loc[cond1, 'fraud_rate_NOT_active_drivers'] += 12   

def median_distance(df):
    #AUMENTAR ESTE VALOR PARA TOMAR MÁS RIDERS
    factor= 0.07
    cond1 =  (df['median_distance_km'] < df['median_distance_km_per_city']*factor) 
    df.loc[cond1, 'total_points'] += 12
    df.loc[cond1, 'fraud_median_distance'] += 12   

def amount_trips_per_hour(df):
    factor= 6
    cond1 =  (df['max_trips_per_hour'] > df['median_max_trips_per_hour_per_city']*factor) 
    #df.loc[cond1, 'total_points'] += 12
    #df.loc[cond1, 'fraud_amount_trips_per_hour'] += 12   

def consecutive_prices(df):
    factor= 6
    cond1 =  (df['biggest_price_repetition'] > df['median_biggest_price_repetition_per_city']*factor) 
    #df.loc[cond1, 'total_points'] += 12
    #df.loc[cond1, 'fraud_biggest_price_repetition'] += 12
    #separar 10-60
    #60-110
    #110-200
    #200>

def get_fraudulent_riders(df):
    df_fraudulent_riders = df[df['total_points']>10]
    return df_fraudulent_riders

def csv_creations(table_fraud):
    table_fraud = table_fraud.drop_duplicates()
    today = datetime.datetime.now().strftime(format='%Y-%m-%d')
    table_fraud.to_csv(path+"/data/potencial_fraud_riders/{}.csv".format(today), sep = ",", index = False)
    table_fraud.to_csv(path+"/data/potencial_fraud_riders/data.csv".format(today), sep = ",", index = False)

def mailing(today, final_df):

    print(final_df)
    from_addr = 'mtala@uber.com'

    to_addr = ['mtala@uber.com']
    #to_addr = ['mtala@uber.com']

    subject = '[Risk] Update RoA Fraudulent riders {}'.format(today)

    body =  '''<!DOCTYPE html><html><body>

    Hi Team,<br>    
    <br>
    Here is the data of potencial fraudulent riders and also those that we banned after same fraudulent behaviour after first warning.
    REDACTAR ESTO
    <ul>
        <li>Amount trips with repeated drivers</li>
        <li>Median distance of their trips</li>
        <li>Amount trips with rejected or waitlisted drivers</li>
    </ul>
    Feel free to contact me in any case. <br>
    <br>
    {0}
    <br>Thanks,<br>
    ______<br>
    Note: This email is autogenerated every time the code runs. <br>
    It is not necessary to respond but please make sure to review the data and provide feedback if necessary to mtala@uber.com</body></html>'''.format(final_df.to_html(index = False, justify = 'center'))

    cc = ['mtala@uber.com']
    #cc = ['bpazos@uber.com','solana.harriet@uber.com','lgostuski@uber.com', 'mtala@uber.com','delfina.louzao@uber.com','slopezromero@uber.com']

    bcc = []

    attachments = [path+"/data/fraudulent_riders/data.csv",path+"/data/potencial_fraud_riders/data.csv"]

    helper = pypostmaster.MailHelper()

    helper.sendmail(from_addr, to_addr, subject, body, cc, bcc, attachments)
    return

