import pandas as pd
import os, time, datetime
import dataframe_image as dfi
import matplotlib
import requests
from queryrunner_client import Client
from dateutil import rrule
from datetime import datetime, timedelta
import pypostmaster

qr = Client(user_email='mtala@uber.com')
##https://querybuilder-ea.uberinternal.com/r/a6rRULj5b/edit
##alerts latam 8x4bOH1zn
run_id = 'xxxxxxxTODO'
params1 = {"temp": "pend"}
params2 = {"temp": "pend_list"}
params3 = {"temp": "daily"}


pend = pd.DataFrame(qr.execute_report(run_id, pii = False, timeout = 10000,parameters=params1).fetchall())
pend_list= pd.DataFrame(qr.execute_report(run_id, pii = False, timeout = 10000,parameters=params2).fetchall())
daily= pd.DataFrame(qr.execute_report(run_id, pii = False, timeout = 10000,parameters=params3).fetchall())

df_daily=daily.style.hide_index()
df_pend=pend.style.hide_index()
df_pend_list=pend_list.style.hide_index()

pend_list.to_csv('listtoreview.csv',index=False)
print(len(pend_list))
current_date = datetime.now().date() 
path = str(os.path.expanduser("~"))+"/"+'mtala'+"_nfs/alerts_latam/"

# to_addr stores email address of the reciever
from_addr='abel.diaz@uber.com'
to_addr = ['abel.diaz@uber.com']

# subject contains the subject of the mail
subject = 'Daily Status Waiting Room MX - Items to review: '+str(len(pend_list))+' Date:'+str(current_date)

# body stores the text contents of the email
body = "Please ignore as part of testing email lib"
# OR
# Html rich content
body = '''\
    <html>
      <head></head>
      <body>
        <p>Hi!<br>
           Here you have the daily performance of the waiting room campaign, this detail includes all the events (earners that went to Waitlist), the average time that earners waited to be Active again, earners that waited 15min , 60min & 120min and earners that have not returned to active (ON_Time) but that they are within an expected time range. If any earner gets stuck in the flow campaign, it will be reflected in the attached report.<br>
        </p>
      </body>
    </html>

    '''+daily.to_html(index=False)+'<br>'+'<br>'+'If you Notice and increase on the Average Time or the amount of Earners/Events on "ON_TIME", it is a clear indication that the FLOW is experiencing and outage/delay.'+'<br>'+'<br>'+'Please review the attached list as there are stuck earners that were changed to Waitlist by the Waiting Room Campaign but they never returned to Active Status, the last status change(Active -> Non Active) is related to the Waiting Room Campaign.'+'<br>'+pend.to_html(index=False)+'<br>'+'<br>'+'Please feel free to share any feedback'+'<br>'+'<br>'+'Please use the following query for additional analysis: https://querybuilder-ea.uberinternal.com/r/dfIoaGBvH/ '+'<br>'+'<br>'+'RFC Link: https://docs.google.com/document/d/1XK9CGt7EANsXUV1dEDqqKw-KZRR0RIgLzo4mjcUjq0Q/edit?usp=sharing '+'<br>'+'<br>'+'Flow Campaign Link: https://flow.uberinternal.com/workflows/cd18e248-551a-4b4a-96c9-11e2768d1354/canvas '



# cc variable stores the list of users for cc recipient. 
cc = ['david.molina@uber.com','tanya.ramirez@uber.com','martins@uber.com','perezi@uber.com','paola.moses@uber.com','eduardo.mendozav@uber.com','gerardo@uber.com']

# bcc variable stores the list of users for cc recipient.
#bcc = ["anshita@uber.com"]

# attachments contains local absolute location to the files to be added as attachments to the mail
#attachments = ["/mnt/cephfs/hadoop-compute/phoenix/yupadhya/test.txt"]
path_to_attachments = [path+'listtoreview.csv']

# create helper object of the MailHelper class
helper = pypostmaster.MailHelper()

# send the email
helper.sendmail(from_addr, to_addr, subject, body,cc,attachments=path_to_attachments)