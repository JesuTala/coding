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
    add_column_points(all_riders)
    analyse_data(all_riders)
    data = get_fraudulent_riders(all_riders)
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

def add_column_points(df):
    df['total_points'] = np.zeros(len(df))

def analyse_data(df):
    for index, row in df.iterrows():
        points_amount_last_trips = update_sum(row['last_trips'], 'none','none')
        points_same_price_as_before = update_sum(row['last_trips'],row['amount_same_price_as_before'],'same_price')
        points_median_distance = update_sum(row['last_trips'],row['median_distance_km'],'median_distance_km')
        points_repeated_drivers = update_sum(row['last_trips'],round(row['num_repeated_drivers']/row['all_drivers']*100,2),'repeated_drivers')
        points_trips_with_rejected_drivers = update_sum(row['last_trips'],round(row['trips_with_rejected_drivers']/row['last_trips']*100,2),'trips_with_rejected_drivers')
        points_median_minutes = update_sum(row['last_trips'],row['median_min_duration'],'median_min_duration')

        df.at[index, 'total_points'] =  points_amount_last_trips+points_same_price_as_before + points_median_distance + points_repeated_drivers + points_trips_with_rejected_drivers + points_median_minutes

def probar_amount_same_price_as_before(merged_df):
    max_possible_fraududulent_interval= 10
    cond1 =  (merged_df['biggest_price_repetition'] > max_possible_fraududulent_interval) & (merged_df['biggest_price_repetition'] <= max_possible_fraududulent_interval) & (20 < merged_df['last_trips']) & (merged_df['last_trips'] <= 100)
    cond2 =  (merged_df['biggest_price_repetition'] > max_possible_fraududulent_interval) & (merged_df['biggest_price_repetition'] <= max_possible_fraududulent_interval) & (100 < merged_df['last_trips']) & (merged_df['last_trips'] <= 200)
    cond3 =  (merged_df['biggest_price_repetition'] > min_possible_fraudulent_value) & (merged_df['biggest_price_repetition'] <= max_possible_fraududulent_interval) & (merged_df['last_trips'] > 200)
    cond4 =  (merged_df['biggest_price_repetition'] <= min_possible_fraudulent_value)
   
    #merged_df.loc[cond1, 'fraud_rate_same_riders'] += 4
    #merged_df.loc[cond2, 'fraud_rate_same_riders'] += 2
    #merged_df.loc[cond3, 'fraud_rate_same_riders'] += 1
    merged_df.loc[cond4, 'fraud_rate_same_riders'] += 12



def update_sum(amount_trips,value, type):
    if 10 <= amount_trips < 60:
        if type=='same_price':
            return points_same_price(value,"first_interval")
        elif type=='median_distance_km':
            return points_median_distance(value)
        elif type=='repeated_drivers':
            return points_repeated_drivers(value,"first_interval")
        elif type=='trips_with_rejected_drivers':
            return points_trips_with_rejected_drivers(value,"first_interval")
        elif type=='median_min_duration':
            return points_median_minutes(value)
        return 0
    elif 60 <= amount_trips < 110:
        if type=='same_price':
            return points_same_price(value,"second_interval")      
        elif type=='median_distance_km':
            return points_median_distance(value)
        elif type=='repeated_drivers':
            return points_repeated_drivers(value,"second_interval")
        elif type=='trips_with_rejected_drivers':
            return points_trips_with_rejected_drivers(value,"second_interval")
        elif type=='median_min_duration':
            return points_median_minutes(value)
        return 1
    elif 110 <= amount_trips < 200:
        if type=='same_price':
            return points_same_price(value,"third_interval")
        elif type=='median_distance_km':
            return points_median_distance(value)
        elif type=='repeated_drivers':
            return points_repeated_drivers(value,"third_interval")
        elif type=='trips_with_rejected_drivers':
            return points_trips_with_rejected_drivers(value,"third_interval")
        elif type=='median_min_duration':
            return points_median_minutes(value)
        return 2
    elif amount_trips>=200:
        if type=='same_price':
            return points_same_price(value,"fourth_interval")
        elif type=='median_distance_km':
            return points_median_distance(value)
        elif type=='repeated_drivers':
            return points_repeated_drivers(value,"fourth_interval")
        elif type=='trips_with_rejected_drivers':
            return points_trips_with_rejected_drivers(value,"fourth_interval")
        elif type=='median_min_duration':
            return points_median_minutes(value)
        return 3

def points_same_price(value,type):
    if type=='first_interval':
        if value==2:
            return 1
        elif  3<=value<=4:
            return 2
        elif  value>=5:
            return 4
        else:
            return 0
    elif type=='second_interval':
        if value==3:
            return 1
        elif  value==4:
            return 2
        elif  value>=5:
            return 3
        else:
            return 0
    elif type=='third_interval' or type=='fourth_interval':
        if value==4:
            return 1
        elif  value==5:
            return 2
        elif  value>=6:
            return 3
        else:
            return 0

def points_median_distance(value):
    if 0<=value<0.5:
        return 4
    elif 0.5<=value<1:
        return 3
    elif 1<=value<1.5:
        return 2
    elif 1.5<=value<=2:
        return 1
    else:
        return 0

def points_repeated_drivers(value,type):
    if type=='first_interval':
        if 0<=value<=30:
            return 0
        elif 30<value<50:
            return 2
        elif 50<=value:
            return 4
    elif type=='second_interval' or type=='third_interval' or type=='fourth_interval':
        if 0<=value<=30:
            return 0
        elif 30<value<50:
            return 3
        elif 50<=value<=100:
            return 5

def points_trips_with_rejected_drivers(value,type):
    if type=='first_interval':
        if 0<=value<=30:
            return 0
        elif 30<value<50:
            return 1
        elif 50<=value<=100:
            return 2
    elif type=='second_interval':
        if 0<=value<=30:
            return 0
        elif 30<value<50:
            return 2
        elif 50<=value<=100:
            return 3
    elif type=='third_interval' or type=='fourth_interval':
        if 0<=value<=30:
            return 0
        elif 30<value<50:
            return 3
        elif 50<=value<=100:
            return 4
      
def points_median_minutes(value):
    if 0<=value<=2:
        return 3
    elif 2<value<4:
        return 2
    return 0
 
def get_fraudulent_riders(df):
    df_fraudulent_riders = df[df['total_points']>5]
    return df_fraudulent_riders

def csv_creations(table_fraud):
    today = datetime.datetime.now().strftime(format='%Y-%m-%d')
    table_fraud.to_csv(path+"/data/fraud_riders/{}.csv".format(today), sep = ",", index = False)
    table_fraud.to_csv(path+"/data/fraud_riders/data.csv".format(today), sep = ",", index = False)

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
