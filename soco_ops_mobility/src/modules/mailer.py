#pip install pypostmaster==1.3
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
import smtplib
import email.encoders
import pypostmaster


def send_email(subj_email_str, from_email_str, to_email_list_str, body_email_str, filenames_list_str):
    
    # Subject and From
    msg = MIMEMultipart()
    msg['Subject'] = subj_email_str
    msg['From'] = from_email_str
    msg['To'] = ", ".join(to_email_list_str)  # List of people to send

    #get all the attachments
    for file in filenames_list_str:
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(open(file, 'rb').read())
        email.encoders.encode_base64(part)
        part.add_header('Content-Disposition', 'attachment; filename="%s"' % file)
        msg.attach(part)
  
    ## Consolidation for Send
    msg.attach(MIMEText(body_email_str, 'plain'))
    s = smtplib.SMTP('localhost')
    s.sendmail(from_email_str, to_email_list_str, msg.as_string())
    s.quit()
    

def sendEmail(subj, body, filenames, cc=[], bcc=[]):
    # create helper object of the MailHelper class
    helper = pypostmaster.MailHelper()
    for to_addr in TO_LIST:
        # send the email
        helper.sendmail(FROM_EMAIL, to_addr, subj, body, cc, bcc, filenames)
    
    
    