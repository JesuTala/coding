from dotenv import dotenv_values
import datetime
# package used to query jira info
import modules.uberjira3 as uberjira3
import requests
import json



base_path ="/home/mtala/mtala_nfs/soco_ops_mobility/scripts/payment/impounds_jira_aut"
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

#token = config['token']
date_today = datetime.datetime.now().strftime(format='%Y-%m-%d')

## Copy the JQL that you are using in your filter in JIRA and paste it here
query = """
    project = SAFE 
    AND issuetype in ("Global Incident / Accident", "LatAm Incident") 
    AND component in ("Alto Valle / 1761 / Argentina / Argentina / LatAm - South Cone / LatAm", "Bahia Blanca / 1894 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Bariloche / 1163 / Argentina / Argentina / LatAm - South Cone / LatAm", "Bariloche / 1163 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Buenos Aires / 805 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Cipolletti / 1785 / Argentina / Argentina / LatAm - South Cone / LatAm", "Ciudad de Santa Fe / 1892 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Comodoro Rivadavia / 1795 / Argentina / Argentina / LatAm - South Cone / LatAm", "Concordia / 1790 / Argentina / Argentina / LatAm - South Cone / LatAm", "Cordoba, Argentina / 1027 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Corrientes / 1784 / Argentina / Argentina / LatAm - South Cone / LatAm", "El Calafate / 1161 / Argentina / Argentina / LatAm - South Cone / LatAm", "El Calafate / 1161 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Formosa / 1896 / Argentina / South Cone / LatAm - Central & South America / LatAm", "La Pampa / 1888 / Argentina / South Cone / LatAm - Central & South America / LatAm", "La Rioja / 1874 / Argentina / Argentina / LatAm - South Cone / LatAm", "Mar del Plata / 1167 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Mendoza / 1171 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Merlo / 1794 / Argentina / Argentina / LatAm - South Cone / LatAm", "Olavarria / 2223 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Parana / 1893 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Pergamino / 1900 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Posadas / 1873 / Argentina / Argentina / LatAm - South Cone / LatAm", "Presidencia Roque Saenz Pena / 2225 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Puerto Iguazu / 1787 / Argentina / Argentina / LatAm - South Cone / LatAm", "Puerto Madryn / 1267 / Argentina / Argentina / LatAm - South Cone / LatAm", "Puerto Madryn / 1267 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Rafaela / 2224 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Reconquista / 2222 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Resistencia / 1786 / Argentina / Argentina / LatAm - South Cone / LatAm", "Rio Cuarto / 1898 / Argentina / Argentina / LatAm - South Cone / LatAm", "Rio Cuarto / 1898 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Rio Gallegos / 2226 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Rosario / 1029 / Argentina / Argentina / LatAm - South Cone / LatAm", "Rosario / 1029 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Salta / 1165 / Argentina / Argentina / LatAm - South Cone / LatAm", "Salta / 1165 / Argentina / South Cone / LatAm - Central & South America / LatAm", "San Fernando del Valle de Catamarca / 1897 / Argentina / South Cone / LatAm - Central & South America / LatAm", "San Juan / 1789 / Argentina / Argentina / LatAm - South Cone / LatAm", "San Luis / 1788 / Argentina / Argentina / LatAm - South Cone / LatAm", "San Rafael / 1899 / Argentina / Argentina / LatAm - South Cone / LatAm", "San Salvador de Jujuy / 1780 / Argentina / Argentina / LatAm - South Cone / LatAm", "Santiago del Estero / 1895 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Tandil / 2221 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Tucuman / 1169 / Argentina / Argentina / LatAm - South Cone / LatAm", "Tucuman / 1169 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Villa Maria / 1791 / Argentina / Argentina / LatAm - South Cone / LatAm", "Villa Mercedes / 1901 / Argentina / South Cone / LatAm - Central & South America / LatAm", "Ushuaia / 1173 / Argentina / South Cone / LatAm - Central & South America / LatAm") 
    AND "Incident - Type" in cascadeOption(15503) 
    AND created >= -4w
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

jql_df.to_csv(base_path + '/ARG/Jira {}.csv'.format(date_today),  encoding='utf-8')

