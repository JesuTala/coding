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
    median = all_riders['amount_same_price_as_before'].median()
    moda = all_riders['amount_same_price_as_before'].mode()
    promedio = all_riders['amount_same_price_as_before'].mean() 
    print(median)
    print(moda)
    print(promedio)
    '''''
    mediana = [0,2,4,6,8,10,12,float('inf')]

    bins_cantidad_trips = [10, 60, 110, 200, float('inf')]

    # Categorizar la columna de compras
    all_riders['rango_trips'] = pd.cut(all_riders['last_trips'], bins_cantidad_trips, right=False, labels=['10-60', '60-110', '110-200', '200+'])

    # Categorizar la columna de sexo
    all_riders['rango_tiempo'] = pd.cut(all_riders['median_min_duration'], mediana, right=False, labels=['0-2','2-4','4-6','6-8','8-10','10-12','12+'])

    # Agrupar por las categorías de sexo y compras, y contar la cantidad de personas en cada combinación de categorías
    resultado = all_riders.groupby(['rango_tiempo', 'rango_trips']).size().unstack().fillna(0).astype(int)
    print(resultado)
    '''''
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

   
def modify_data_riders_df(df):
    df['total_points'] = np.zeros(len(df))




def distinct_rider_over_trip(df,total_life_trips,threshold):
    for index, row in df.iterrows():
        if row['total_life_trips']<total_life_trips and row['last_trips']>30:
            if row['unique_riders_rate'] <= threshold:
                df.loc[index, 'fraud_rate_same_riders'] = 1
            else:
                df.loc[index, 'fraud_rate_same_riders'] = 0
        else:
            df.loc[index, 'fraud_rate_same_riders'] = 0

def median_trip_distances(df,total_life_trips,threshold):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>30:
            if row['median_distance_km'] <= threshold:
                df.loc[index, 'fraud_median_distance'] = 1
            else:
                df.loc[index, 'fraud_median_distance'] = 0
        else:
                df.loc[index, 'fraud_median_distance'] = 0

def small_enough_median_trip_distances(df,total_life_trips,threshold):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>30:
            if row['median_distance_km'] <= threshold:
                df.loc[index, 'only_fraud_median_distance'] = 1
            else:
                df.loc[index, 'only_fraud_median_distance'] = 0
        else:
                df.loc[index, 'only_fraud_median_distance'] = 0

def percentage_cash_trips(df,total_life_trips,threshold):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>30:
            if row['cash_trip_rate'] > threshold:
                df.loc[index, 'fraud_cash_method'] = 1
            else:
                df.loc[index, 'fraud_cash_method'] = 0
        else:
                df.loc[index, 'fraud_cash_method'] = 0

def margin_cases(df,total_life_trips):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>70:
            if 1.5<row['median_distance_km'] <= 2.4 and row['unique_riders_rate'] <=0.75:
                df.loc[index, 'fraud_margin_cases'] = 1
            else:
                df.loc[index, 'fraud_margin_cases'] = 0
        else:
                df.loc[index, 'fraud_margin_cases'] = 0

def small_distance_only(df,total_life_trips):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>70:
            if  row['median_distance_km'] <= 1.5 and row['cash_trip_rate']> 0.97:
                df.loc[index, 'small_distance_only'] = 1
            else:
                df.loc[index, 'small_distance_only'] = 0
        else:
                df.loc[index, 'small_distance_only'] = 0

def analize_riders(df):
    #total_life_trips=15000
    total_life_trips=12000
    modify_data_riders_df(df)
    distinct_rider_over_trip(df,total_life_trips, threshold=0.95)
    median_trip_distances(df,total_life_trips,threshold=1.5)
    percentage_cash_trips(df,total_life_trips,threshold=0.99)
    small_enough_median_trip_distances(df,total_life_trips,threshold=0.3)
    small_distance_only(df,total_life_trips)
    margin_cases(df,total_life_trips)


def conditions_to_tag_fraudulent_rider(df):
    for index, row in df.iterrows():
        sum_all_fraud_columns = row['fraud_median_distance']+ row['fraud_rate_same_riders'] + row['fraud_cash_method']
        only_fraud_median_distance = row['only_fraud_median_distance']
        only_margin_cases = row['fraud_margin_cases']
        small_distance_only = row['small_distance_only']
        if (sum_all_fraud_columns==3) or (only_fraud_median_distance==1) or (only_margin_cases==1) or (small_distance_only==1):
            df.loc[index, 'is_fraudulent'] = 1
        else:
            df.loc[index, 'is_fraudulent'] = 0


def df_only_fraudulent_riders(df):
    final_df = df.loc[df['is_fraudulent'] == 1]
    final_df=final_df.drop_duplicates()
    return final_df


def csv_creations(table_fraud, today):
    table_fraud.to_csv(path+"/data/table_fraud_{}.csv".format(today), sep = ";", index = False)
    table_fraud.to_csv(path+"/data/data.csv".format(today), sep = ";", index = False)

def alert_amount_tag_riders(amount_tag_riders, threshold):
    if(amount_tag_riders>=threshold):
        return (amount_tag_riders)
    else:
        return False


def mailing(today, final_df):
    #if(alert!=False):
    #    message= f"OJO: Se prendió alerta por cantidad de personas taggeadas {alert}"
    #else:
    #    message=" "
    from_addr = 'mtala@uber.com'

    
    to_addr = ['mtala@uber.com']
    #to_addr = ['mtala@uber.com']

    subject = '[Risk] Update RoA Fraudulent riders {}'.format(today)

    body =  '''<!DOCTYPE html><html><body>

    Hola Team,<br>

    <br>Les comparto información con respecto a:<br>
    <br>
    - riders considerados fraudulentos dado:
    <ul>
        <li>cantidad de viajes con el mismo rider  </li>
        <li>mediana de sus trips </li>
        <li>cantidad de cash trips </li>
    </ul>
    <br>Les pido que cualquier caso me comenten.<br>
    <br>
    {0}
    <br>Gracias,<br>
    ______<br>
    Note: This email is autogenerated every time the code runs. <br>
    It is not necessary to respond but please make sure to review the data and provide feedback if necessary to mtala@uber.com</body></html>'''.format(final_df.to_html(index = False, justify = 'center'))

    cc = ['mtala@uber.com']
    #cc = ['bpazos@uber.com','solana.harriet@uber.com','lgostuski@uber.com', 'mtala@uber.com','delfina.louzao@uber.com','slopezromero@uber.com']

    bcc = []

    attachments = [path+"/data/fraud_riders/data.csv"]

    helper = pypostmaster.MailHelper()

    helper.sendmail(from_addr, to_addr, subject, body, cc, bcc, attachments)
    return


''''
data_riders_df=run_query()
df = data_riders_df.copy()
analize_riders(df)
conditions_to_tag_fraudulent_rider(df)
final_df = df_only_fraudulent_riders(df)

today = datetime.today().strftime("%Y-%m-%d")
columns_to_keep = ['rider_uuid','rejected_date', 'city_name','total_life_trips','last_trips', 'median_distance_km','unique_riders_rate','cash_trip_rate','is_fraudulent','days_in_app']
final_df = final_df.drop(columns=[col for col in final_df.columns if col not in columns_to_keep])
csv_creations(final_df, today)

mailing(today, final_df)
add_info_to_csv(final_df)
'''

