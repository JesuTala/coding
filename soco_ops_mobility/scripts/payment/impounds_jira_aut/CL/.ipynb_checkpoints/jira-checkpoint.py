import os
import datetime
# package used to query jira info
import modules.uberjira3 as uberjira3
import requests
import json
from dotenv import load_dotenv,dotenv_values

load_dotenv()


base_path ='/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut'
config = dotenv_values(base_path+ "/.env")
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
print(token)

date_today = datetime.datetime.now().strftime(format='%Y-%m-%d')

## Copy the JQL that you are using in your filter in JIRA and paste it here
query = """
    project = SAFE 
    AND issuetype in ("Global Incident / Accident", "LatAm Incident") 
    AND component in ("Antofagasta / 1492 / Chile / South Cone / LatAm - Central & South America / LatAm", "Arica / 1500 / Chile / South Cone / LatAm - Central & South America / LatAm", "Calama / 1503 / Chile / South Cone / LatAm - Central & South America / LatAm", "Concepcion / 1357 / Chile / South Cone / LatAm - Central & South America / LatAm", "Copiapo / 1504 / Chile / South Cone / LatAm - Central & South America / LatAm", "Coyhaique / 1752 / Chile / Chile / LatAm - South Cone / LatAm", "Iquique / 1501 / Chile / South Cone / LatAm - Central & South America / LatAm", "JUMP Santiago / 148 / Chile / Chile / LatAm - South Cone / LatAm", "La Serena / 1496 / Chile / South Cone / LatAm - Central & South America / LatAm", "La Serena Chile", "Los Andes / 1581 / Chile / Chile / LatAm - South Cone / LatAm", "Osorno / 1502 / Chile / South Cone / LatAm - Central & South America / LatAm", "Ovalle / 1570 / Chile / South Cone / LatAm - Central & South America / LatAm", "Puerto Montt / 1519 / Chile / South Cone / LatAm - Central & South America / LatAm", "Punta Arenas / 1505 / Chile / South Cone / LatAm - Central & South America / LatAm", "Rancagua / 1493 / Chile / South Cone / LatAm - Central & South America / LatAm", "Santiago, Chile / 148 / Chile / South Cone / LatAm - Central & South America / LatAm", "Talca / 1494 / Chile / South Cone / LatAm - Central & South America / LatAm", "Temuco / 1495 / Chile / South Cone / LatAm - Central & South America / LatAm", "Valdivia / 1497 / Chile / South Cone / LatAm - Central & South America / LatAm", "Valparaiso / 1356 / Chile / South Cone / LatAm - Central & South America / LatAm") 
    AND "Incident - Type" in cascadeOption(15503)
    AND created >= -4w
    ORDER BY cf[15151] ASC
"""
#AND created >= -4w
#AND created >= 2022-01-01 AND created <= 2022-06-17
jira_fields = [
    'Created',
    'UUID',
    'Issue Type',
    'Payment Week',
    'Driver Name',
    'Trip Link',
    'Driver Tools Link',
    'Driver Ticket'
]

jira = uberjira3.UberJira3(token)


jql_df = jira.jql_pull(query, fields = jira_fields)
#print(jql_df)

# Data formatting
for i, row in enumerate(jql_df['issuetype']):
    jql_df['issuetype'][i] = jql_df['issuetype'][i]['name']
jql_df.columns = ['Issue key', 'Created', 'Issue id', 'Issue Type','Custom field (Payment Week)', 'Custom field (Driver Name)', 'Custom field (Trip Link)', 'Custom field (Driver Tools Link)', 'Custom field (Driver Ticket Link)']


jql_df.to_csv(base_path + '/CL/Jira {}.csv'.format(date_today),  encoding='utf-8')

