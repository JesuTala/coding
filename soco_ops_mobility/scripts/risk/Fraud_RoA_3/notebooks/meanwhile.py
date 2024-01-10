import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os.path
import matplotlib.pyplot as plt
from queryrunner_client import Client
import time
pd.options.display.max_columns = None
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
import smtplib
import email.encoders
import traceback
import pypostmaster
import sys

from scipy import stats
sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/src/others')
from styled_table import styled_table 

path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Fraud_RoA_3'

def run_query(today):
    ldap = 'mtala'
    id_query = '731DiXEct' #61f87d68-6e95-4266-a66b-872ba382e4e3
    if os.path.exists(f"{path}/data_query/{today}.csv"):
        print("Data already exists")
        df_query = pd.read_csv(f"{path}/data_query/{today}.csv")
    else:
        print("Running query...")
        qr_client = Client(user_email=f'{ldap}@uber.com')
        qr_cursor = qr_client.execute_report(report_id=id_query)
        df_query = pd.DataFrame(qr_cursor.load_data())
        df_query.to_csv(f"{path}/data_query/{today}.csv")
    
    return df_query
    
def modify_data_drivers_df(df):
    df['fraud_rate_same_riders'] = np.zeros(len(df))
    df['fraud_median_distance'] = np.zeros(len(df))
    df['fraud_amount_trips_per_hour'] = np.zeros(len(df))
    df['fraud_cash_method'] = np.zeros(len(df))
    df['fraud_biggest_price_repetition'] = np.zeros(len(df))
    df['fraud_points'] = np.zeros(len(df))



def merge_info_per_city_with_df(df,unique_riders_rate_per_city_df, median_distances_per_city_df,median_trips_per_hour_per_city,get_median_biggest_price_repetition_per_city ):
    merged_df_1 = pd.merge(df, unique_riders_rate_per_city_df[['city_name', 'median_unique_riders_rate_per_city']], on='city_name', how='left')
    merged_df_2 = pd.merge(merged_df_1, median_distances_per_city_df[['city_name', 'median_distance_km_per_city']], on='city_name', how='left')
    merged_df_3 = pd.merge(merged_df_2, median_trips_per_hour_per_city[['city_name', 'median_max_trips_per_hour_per_city']], on='city_name', how='left')
    merged_df = pd.merge(merged_df_3, get_median_biggest_price_repetition_per_city[['city_name', 'median_biggest_price_repetition_per_city']], on='city_name', how='left')
    return merged_df

def get_median_distance_per_city(df):
    median_distances_per_city = df.groupby('city_name')['median_distance_km'].median()
    median_distances_per_city_df = median_distances_per_city.reset_index()
    median_distances_per_city_df.columns = ['city_name', 'median_distance_km_per_city']  
    return median_distances_per_city_df

def get_amount_tips_per_hour_per_city(df):
    median_max_trips_per_hour = df.groupby('city_name')['max_trips_per_hour'].median()
    median_max_trips_per_hour_df = median_max_trips_per_hour.reset_index()
    median_max_trips_per_hour_df.columns = ['city_name', 'median_max_trips_per_hour_per_city']  
    return median_max_trips_per_hour_df

def get_median_biggest_price_repetition_per_city(df):
    median_biggest_price_repetition_per_city = df.groupby('city_name')['biggest_price_repetition'].median()
    median_biggest_price_repetition_per_city_df = median_biggest_price_repetition_per_city.reset_index()
    median_biggest_price_repetition_per_city_df.columns = ['city_name', 'median_biggest_price_repetition_per_city']  
    return median_biggest_price_repetition_per_city_df

def get_unique_riders_rate_per_city(df):
    unique_riders_rate_per_city = df.groupby('city_name')['unique_riders_rate'].median()
    unique_riders_rate_per_city_df = unique_riders_rate_per_city.reset_index()
    unique_riders_rate_per_city_df.columns = ['city_name', 'median_unique_riders_rate_per_city']  
    return unique_riders_rate_per_city_df

def distinct_rider_over_trip(merged_df):
    #multiply by 0.8 to say that the merged_df['unique_riders_rate'] has to be more than 20% less of the
    min_possible_fraudulent_value = merged_df['median_unique_riders_rate_per_city']*0.55
    max_possible_fraududulent_interval = merged_df['median_unique_riders_rate_per_city']*0.96

    cond1 =  (merged_df['unique_riders_rate'] > min_possible_fraudulent_value) & (merged_df['unique_riders_rate'] <= max_possible_fraududulent_interval) & (20 < merged_df['last_trips']) & (merged_df['last_trips'] <= 100)
    cond2 =  (merged_df['unique_riders_rate'] > min_possible_fraudulent_value) & (merged_df['unique_riders_rate'] <= max_possible_fraududulent_interval) & (100 < merged_df['last_trips']) & (merged_df['last_trips'] <= 200)
    cond3 =  (merged_df['unique_riders_rate'] > min_possible_fraudulent_value) & (merged_df['unique_riders_rate'] <= max_possible_fraududulent_interval) & (merged_df['last_trips'] > 200)
    cond4 =  (merged_df['unique_riders_rate'] <= min_possible_fraudulent_value)
   
    #merged_df.loc[cond1, 'fraud_rate_same_riders'] += 4
    #merged_df.loc[cond2, 'fraud_rate_same_riders'] += 2
    #merged_df.loc[cond3, 'fraud_rate_same_riders'] += 1
    merged_df.loc[cond4, 'fraud_rate_same_riders'] += 12

def median_trip_distances(merged_df):

    # se realizó esto en base a la median de BBAA que es 5.5. Se multiplicó en cond1 para que diese 0.8, cond2 para q diera entre 0.8 y 1 y cond3 para que diera entre 1 y 1.5
    cond1 =  (merged_df['last_trips'] > 20) & (merged_df['median_distance_km'] <= merged_df['median_distance_km_per_city']*0.14)
    cond2 =  (merged_df['last_trips'] > 20) & (merged_df['median_distance_km'] > merged_df['median_distance_km_per_city']*0.14) & (merged_df['median_distance_km'] <= merged_df['median_distance_km_per_city']*0.19)
    cond3 =  (merged_df['last_trips'] > 20) & (merged_df['median_distance_km'] > merged_df['median_distance_km_per_city']*0.19) & (merged_df['median_distance_km'] <= merged_df['median_distance_km_per_city']*0.27)
    
    merged_df.loc[cond1, 'fraud_median_distance'] += 12
    #merged_df.loc[cond2, 'fraud_median_distance'] += 5
    #merged_df.loc[cond3, 'fraud_median_distance'] += 3
    
def percentage_cash_trips(merged_df):
    cond1 = (merged_df['last_trips'] > 20) & (merged_df['cash_trip_rate'] < 0.6)
    merged_df.loc[cond1, 'fraud_cash_method'] -= 0

def amount_trips_per_hour(merged_df):
    value_city = merged_df['median_max_trips_per_hour_per_city']
    cond1 = (merged_df['last_trips'] > 20) & (value_city * 1.25 <= merged_df['max_trips_per_hour']) & (merged_df['max_trips_per_hour'] <= value_city*1.8)
    cond2 = (merged_df['last_trips'] > 20) & (value_city * 1.8  <  merged_df['max_trips_per_hour']) & (merged_df['max_trips_per_hour'] <= value_city*2.5)
    cond3 = (merged_df['last_trips'] > 20) & (value_city * 2.5  < merged_df['max_trips_per_hour']) & (merged_df['max_trips_per_hour']  <= value_city*3.5)
    cond4 = (value_city*3.5 < merged_df['max_trips_per_hour'])

    #merged_df.loc[cond1, 'fraud_amount_trips_per_hour'] += 1
    #merged_df.loc[cond2, 'fraud_amount_trips_per_hour'] += 3
    #merged_df.loc[cond3, 'fraud_amount_trips_per_hour'] += 7
    merged_df.loc[cond4, 'fraud_amount_trips_per_hour'] += 12

def trips_same_price(merged_df):
    value_city = merged_df['median_biggest_price_repetition_per_city']
    cond1 = (merged_df['last_trips'] > 20) & (value_city*2 <= merged_df['biggest_price_repetition']) & (merged_df['biggest_price_repetition'] <= value_city*3)
    cond2 = (merged_df['last_trips'] > 20) & (value_city*3 <  merged_df['biggest_price_repetition']) & (merged_df['biggest_price_repetition'] <= value_city*5)
    cond3 = (merged_df['last_trips'] > 20) & (value_city*5.4 <  merged_df['biggest_price_repetition'])

    #merged_df.loc[cond1, 'fraud_biggest_price_repetition'] += 3
    #merged_df.loc[cond2, 'fraud_biggest_price_repetition'] += 5
    merged_df.loc[cond3, 'fraud_biggest_price_repetition'] += 12

def analize_drivers(merged_df):
    modify_data_drivers_df(merged_df)
    distinct_rider_over_trip(merged_df)
    median_trip_distances(merged_df)
    percentage_cash_trips(merged_df)
    amount_trips_per_hour(merged_df)
    trips_same_price(merged_df)

def get_final_score(df):
    for index, row in df.iterrows():
        sum_all_fraud_columns = row['fraud_median_distance']+ row['fraud_rate_same_riders'] + row['fraud_amount_trips_per_hour'] + row['fraud_biggest_price_repetition'] + row['fraud_cash_method']
        df.loc[index, 'fraud_points'] = sum_all_fraud_columns

def df_only_fraudulent_drivers(df):
    final_df = df.loc[(df['fraud_points'] >= 10) & (df['total_life_trips']<2000) & (df['cash_trip_rate']>0.5)]
    final_df=final_df.drop_duplicates()
    return final_df

def csv_creations(table_fraud, today):
    table_fraud.to_csv(path+"/data/table_fraud_{}.csv".format(today), sep = ",", index = False)
    table_fraud.to_csv(path+"/data/data.csv".format(today), sep = ",", index = False)

def add_info_to_csv(new_df):

    archivo_csv = path+'/notebooks/data_fraud_roa.csv'

    df_existente = pd.read_csv(archivo_csv, sep = ",")
    df_actualizado = pd.concat([df_existente, new_df], ignore_index=True)
    df_actualizado.to_csv(archivo_csv, index=False)

def find_threshold_without_outliers(df, variable):
    df_without_nan = df.dropna(subset=[variable])
    data = df_without_nan[variable]
    
    q1 = np.percentile(data, 25)
    q3 = np.percentile(data, 75)
    iqr = q3 - q1 #rango intercuartil
    print(f"Cantidad datos con outliers: {df_without_nan[variable].shape[0]}")
    threshold = 1.5 * iqr
    outlier_free_data = [element for element in data if q1-threshold <= element <= q3 + threshold]

    df_free_outlier = pd.DataFrame(outlier_free_data,columns=[variable])
    column = df_free_outlier[variable]
    print(f"Cantidad datos sin outliers: {df_free_outlier[variable].shape[0]}")

    # Cálculo de estadísticas
    median = column.median()
    mode = stats.mode(column)[0][0]
    mean = column.mean()
    percentile_90 = np.percentile(column, 90)
    percentile_95 = np.percentile(column, 95)

    print("Mediana:", median)
    print("Moda:", mode)
    print("Promedio:", mean)
    print("Percentil 90:", percentile_90)
    print("Percentil 95:", percentile_95)

def find_threshold_with_outliers(df,variable):
    df_without_nan = df.dropna(subset=[variable])
    column = df_without_nan[variable]

    # Cálculo de estadísticas
    median = column.median()
    mode = stats.mode(column)[0][0]
    mean = column.mean()
    percentile_90 = np.percentile(column, 90)
    percentile_95 = np.percentile(column, 95)

    print("Mediana:", median)
    print("Moda:", mode)
    print("Promedio:", mean)
    print("Percentil 90:", percentile_90)
    print("Percentil 95:", percentile_95)

def mailing(today, final_df):

    if len(final_df)>200:
        daily=pd.DataFrame()
    else:
        daily=final_df
    from_addr = 'mtala@uber.com'

    
    #to_addr = ['tobias.bembhy@uber.com']
    to_addr = ['mtala@uber.com']

    subject = '[ARG] Fraudulent Drivers {}'.format(today)

    body =  '''<!DOCTYPE html><html><body>

    Hi Team,<br>    
    <br>
    - Drivers considered fraudulent due to:
    <ul>
        <li>Amount repeated riders </li>
        <li>Median distance of their trips </li>
        <li>Amount trips per hour </li>
        <li>Amount consecutive trips with the same base price</li>
    </ul>
    Feel free to contact me in any case. <br>
    <br>
    {0}
    <br>Thanks,<br>
    ______<br>
    Note: This email is autogenerated every time the code runs. <br>
    It is not necessary to respond but please make sure to review the data and provide feedback if necessary to mtala@uber.com</body></html>'''.format(styled_table(daily,['fraud_points']))

    cc = ['mtala@uber.com']
    #cc = ['bpazos@uber.com','solana.harriet@uber.com','lgostuski@uber.com','mtala@uber.com','delfina.louzao@uber.com','slopezromero@uber.com','daniela.monje@uber.com','alfonso.bron@uber.com']

    bcc = []

    attachments = [path+"/data/data.csv"]

    helper = pypostmaster.MailHelper()

    helper.sendmail(from_addr, to_addr, subject, body, cc, bcc, attachments)
    return

def join_data_with_data_per_city(df):
    unique_riders_rate_per_city = get_unique_riders_rate_per_city(df)
    median_distance_per_city = get_median_distance_per_city(df)
    median_trips_per_hour_per_city = get_amount_tips_per_hour_per_city(df)
    median_biggest_price_repetition_per_city = get_median_biggest_price_repetition_per_city(df)
    merged_df = merge_info_per_city_with_df(df, unique_riders_rate_per_city, median_distance_per_city, median_trips_per_hour_per_city,median_biggest_price_repetition_per_city)
    return merged_df

def main():
    today = datetime.today().strftime("%Y-%m-%d")
    data_drivers_df=run_query(today)
    df = data_drivers_df.copy()
    merged_df = join_data_with_data_per_city(df)
    analize_drivers(merged_df)

    get_final_score(merged_df)
    final_df = df_only_fraudulent_drivers(merged_df)

    columns_to_keep = ['driver_uuid', 'driver_flow','city_name','days_in_app','total_life_trips','last_trips','total_incentives', 'cash_trip_rate','median_distance_km','num_riders_fraud_flag','num_legit_riders','unique_riders_rate','biggest_price_repetition','max_trips_per_hour','fraud_rate_same_riders','fraud_median_distance','fraud_amount_trips_per_hour','fraud_cash_method','fraud_biggest_price_repetition','fraud_points']
    final_df = final_df.drop(columns=[col for col in final_df.columns if col not in columns_to_keep])
    final_df.drop_duplicates(subset=['driver_uuid'],inplace=True)
    csv_creations(final_df, today)
    mailing(today, final_df)
    add_info_to_csv(final_df)



main()