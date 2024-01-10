from dotenv import load_dotenv,dotenv_values
import datetime
import os
import sys
sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut/ARG')
import modules.uberjira3 as uberjira3
import requests
import json

# Carga las variables de entorno desde el archivo .env
load_dotenv()



base_path ='/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut'
config = dotenv_values(base_path+ "/.env")
# package used to query jira info





## OLD: to get a token go to the following URL: https://jira.uberinternal.com/oidauth/offline

payload = {
            "Content-Type": "application/x-www-form-urlencoded",
            "grant_type":"client_credentials", 
            "audience":"jira.uberinternal.com"
        }
client_id = config['client_id'] 
client_secret = config['client_secret'] 
r = requests.post('https://usso.uberinternal.com/oauth2/token', 
                    data=payload,
                    auth = (client_id, client_secret),
                    headers = {}
            )
token = json.loads(r.content)["access_token"]

#token = config['token']
date_today = datetime.datetime.now().strftime(format='%Y-%m-%d')

## Copy the JQL that you are using in your filter in JIRA and paste it here
query = """
    project = SAFE 
    AND issuetype in ("Global Incident / Accident", "LatAm Incident") 
    AND component in ("Caaguazu / 2050 / Paraguay / Uruguay & Paraguay / LatAm - South Cone / LatAm", "Canelones / 1909 / Uruguay / Uruguay & Paraguay / LatAm - South Cone / LatAm", "Ciudad del Este  / 1910 / Paraguay / Uruguay & Paraguay / LatAm - South Cone / LatAm", "Encarnacion / 1915 / Paraguay / Uruguay & Paraguay / LatAm - South Cone / LatAm", "Montevideo / 205 / Uruguay / South Cone / LatAm - Central & South America / LatAm", "Paysandu / 2013 / Uruguay / Uruguay & Paraguay / LatAm - South Cone / LatAm", "Punta del Este / 1540 / Uruguay / South Cone / LatAm - Central & South America / LatAm", "Salto / 2012 / Uruguay / Uruguay & Paraguay / LatAm - South Cone / LatAm") 
    AND "Incident - Type" in cascadeOption(15503) 
    AND created >= -49w
    ORDER BY cf[15151] ASC
"""
#AND created >= 2022-01-01 AND created <= 2022-06-17
#AND created >= -4w 

jira_fields = [
    'Created',
    'Status',
    'UUID',
    'Issue Type',
    'Payment Week',
    'Driver Name',
    'Trip Link',
    'Driver Tools Link'
]
jira = uberjira3.UberJira3(token)
jql_df = jira.jql_pull(query, fields = jira_fields)
#print(jql_df)

# Data formatting
for i, row in enumerate(jql_df['issuetype']):
    jql_df['issuetype'][i] = jql_df['issuetype'][i]['name']

for i, row in enumerate(jql_df['status']):
    jql_df['status'][i] = jql_df['status'][i]['name']

jql_df.columns = ['Issue key', 'Created', 'Status', 'Issue id', 'Issue Type','Custom field (Payment Week)', 'Custom field (Driver Name)', 'Custom field (Trip Link)', 'Custom field (Driver Tools Link)' ]

jql_df.to_csv(base_path + '/UY/Jira {}.csv'.format(date_today),  encoding='utf-8')


