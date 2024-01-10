import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import matplotlib.pyplot as plt
from queryrunner_client import Client
import time
import os

pd.options.display.max_columns = None
import time
import re
import Levenshtein
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
import smtplib
import email.encoders
import traceback
import pypostmaster
from IPython.core.display import display, HTML

import sys

sys.path.append("/home/mtala/mtala_nfs/soco_ops_mobility/src/")
path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Dupe_Accounts_Referrals_CL_2/data'

from modules.querybuilder import QueryBuilder
import pypostmaster


def get_data_from_query():
    ldap = "mtala"
    data = "JqNSVSBW1"  # https://querybuilder-ea-dca1.uberinternal.com/r/JqNSVSBW1/
    qr_client = Client(user_email=f"{ldap}@uber.com")
    qr_cursor = qr_client.execute_report(report_id=data)
    fraudReferallsDriversRaw = pd.DataFrame(qr_cursor.load_data())
    return fraudReferallsDriversRaw


def filter_inviters_with_less_than_threshold_of_invitees(df, threshold=10):
    count_invitees = df.groupby("inviter_uuid")["invitee_uuid"].transform("count")
    inviters_with_more_than_10_invitees = df[count_invitees > threshold]
    return inviters_with_more_than_10_invitees


def fake_domains():
    fake_domains_list = [
        "yopmail",
        "1xp.fr",
        "cpc.cx",
        "0cd.cn",
        "prc.cx",
        "ab34.fr",
        "e3b.org",
        "new.ovh",
        "o--b.tk",
        "ves.ink",
        "ip11.tk",
        "tokai.tk",
        "q0.us.to",
        "zx81.ovh",
        "wishy.fr",
        "otiss.gq",
        "bmn.ch.ma",
        "sdj.fr.nf",
        "iya.fr.nf",
        "afw.fr.nf",
        "mail34.fr",
        "mynes.com",
        "dao.pp.ua",
        "nori24.tv",
        "lerch.ovh",
        "breizh.im",
        "six25.biz",
        "art.fr.cr",
        "red.fr.cr",
        "ywzmb.top",
        "nyndt.top",
        "isep.fr.nf",
        "noreply.fr",
        "pliz.fr.nf",
        "noyp.fr.nf",
        "zouz.fr.nf",
        "hunnur.com",
        "wxcv.fr.nf",
        "zorg.fr.nf",
        "imap.fr.nf",
        "redi.fr.nf",
        "dlvr.us.to",
        "y.iotf.net",
        "zinc.fr.nf",
        "ym.cypi.fr",
        "yop.too.li",
        "dmts.fr.nf",
        "binich.com",
        "wzofit.com",
        "battery.pw",
        "jmail.fr.nf",
        "zimel.fr.cr",
        "yaloo.fr.nf",
        "jinva.fr.nf",
        "ag.prout.be",
        "ba.prout.be",
        "es.prout.be",
        "us.prout.be",
        "ealea.fr.nf",
        "nomes.fr.nf",
        "yop.kd2.org",
        "alves.fr.nf",
        "bibi.biz.st",
        "ymail.rr.nu",
        "bboys.fr.nf",
        "ma.ezua.com",
        "ma.zyns.com",
        "mai.25u.com",
        "nomes.fr.cr",
        "autre.fr.nf",
        "mail.n3t.be",
        "lsyx0.rr.nu",
        "tweet.fr.nf",
        "pamil.1s.fr",
        "pamil.fr.nf",
        "ymail.1s.fr",
        "15963.fr.nf",
        "popol.fr.nf",
        "pmail.1s.fr",
        "flobo.fr.nf",
        "toolbox.ovh",
        "bin-ich.com",
        "sindwir.com",
        "mabal.fr.nf",
        "degap.fr.nf",
        "yop.uuii.in",
        "jetable.org",
        "ypm.liame.tk",
        "pasdus.fr.cr",
        "gland.xxl.st",
        "nospam.fr.nf",
        "azeqsd.fr.nf",
        "le.monchu.fr",
        "nikora.fr.nf",
        "sendos.fr.nf",
        "mai.dhcp.biz",
        "cubox.biz.st",
        "fhpfhp.fr.nf",
        "c-eric.fr.nf",
        "c-eric.fr.cr",
        "bahoo.biz.st",
        "upc.infos.st",
        "gggggg.fr.cr",
        "spam.aleh.de",
        "alphax.fr.nf",
        "habenwir.com",
        "ist-hier.com",
        "sind-wir.com",
        "sindhier.com",
        "wir-sind.com",
        "myself.fr.nf",
        "yop.mabox.eu",
        "vip.ep77.com",
        "email.jjj.ee",
        "atriox.rf.gd",
        "paulprems.cf",
        "yahooz.xxl.st",
        "tiscali.fr.cr",
        "altrans.fr.nf",
        "yoptruc.fr.nf",
        "kyuusei.fr.nf",
        "ac-cool.c4.fr",
        "certexx.fr.nf",
        "dede.infos.st",
        "sake.prout.be",
        "eureka.0rg.fr",
        "yotmail.fr.nf",
        "miloras.fr.nf",
        "nikora.biz.st",
        "cabiste.fr.nf",
        "galaxim.fr.nf",
        "fuppurge.info",
        "doviaso.fr.cr",
        "pitiful.pp.ua",
        "ggmail.biz.st",
        "dis.hopto.org",
        "yop.kyriog.fr",
        "1.8259law.com",
        "icidroit.info",
        "alkonealko.cz",
        "yop.mc-fly.be",
        "spam.9001.ovh",
        "tmp.x-lab.net",
        "mail.hsmw.net",
        "y.dldweb.info",
        "haben-wir.com",
        "sind-hier.com",
        "adresse.fr.cr",
        "assurmail.net",
        "yop.smeux.com",
        "korekgas.info",
        "altmailact.tk",
        "alyxgod.rf.gd",
        "mail.ip100.tk",
        "mailadresi.tk",
        "mailbox.biz.st",
        "elmail.4pu.com",
        "carioca.biz.st",
        "mickaben.fr.nf",
        "mickaben.fr.cr",
        "ac-malin.fr.nf",
        "gimuemoa.fr.nf",
        "woofidog.fr.nf",
        "rygel.infos.st",
        "cheznico.fr.cr",
        "contact.biz.st",
        "rapidefr.fr.nf",
        "calendro.fr.nf",
        "calima.asso.st",
        "cobal.infos.st",
        "terre.infos.st",
        "imails.asso.st",
        "warlus.asso.st",
        "carnesa.biz.st",
        "jackymel.xl.cx",
        "mail.tbr.fr.nf",
        "webstore.fr.nf",
        "freemail.fr.cr",
        "mr-email.fr.nf",
        "abo-free.fr.nf",
    ]
    return fake_domains_list


def invitee_or_inviter_have_fake_domain(df, fake_domains_list):
    # yopmail_invitee = df.loc[df['invitee_domain'] in fake_domains_list, ('invitee_uuid', 'invitee_disable', 'invitee_status', 'invitee_domain')]

    invitee_fake_domains = df[df["invitee_domain"].isin(fake_domains_list)]
    invitee_fake_domains = invitee_fake_domains[
        ["invitee_uuid", "invitee_disable", "invitee_status", "invitee_domain"]
    ]
    invitee_fake_domains.rename(
        columns={
            "invitee_uuid": "driver_uuid",
            "invitee_disable": "disable",
            "invitee_status": "status",
            "invitee_domain": "domain",
        },
        inplace=True,
    )

    inviter_fake_domains = df[df["inviter_domain"].isin(fake_domains_list)]
    inviter_fake_domains = inviter_fake_domains[
        ["inviter_uuid", "inviter_disable", "inviter_status", "inviter_domain"]
    ]
    inviter_fake_domains.rename(
        columns={
            "inviter_uuid": "driver_uuid",
            "inviter_disable": "disable",
            "inviter_status": "status",
            "inviter_domain": "domain",
        },
        inplace=True,
    )

    df_fraud_drivers = pd.concat(
        [inviter_fake_domains, invitee_fake_domains], ignore_index=True
    )
    df_fraud_drivers_filter = df_fraud_drivers[df_fraud_drivers["disable"] == 0]
    df_fraud_drivers_filter = df_fraud_drivers_filter.drop_duplicates()

    df_fraud_drivers_filter_F = df_fraud_drivers[df_fraud_drivers["disable"] == 1]
    df_fraud_drivers_filter_F = df_fraud_drivers_filter_F.drop_duplicates()

    print(df_fraud_drivers_filter.count())
    print(df_fraud_drivers_filter_F.count())

    df_fraud_drivers_filter["reason"] = "fake domain"
    return df_fraud_drivers_filter


def get_similarity_between_emails_invitee_inviter(row):
    email_invitee = row["email_name_invitee"] 
    email_inviter = row["email_name_inviter"]

    lower_email_invitee = str.lower(email_invitee)
    nopunc_email_invitee = re.sub("[!@#$%^&*()-=+.,]", " ", lower_email_invitee)
    nonum_email_invitee = re.sub(r"[0-9]+", "", nopunc_email_invitee).strip()

    lower_email_inviter = str.lower(str.split(email_inviter, "@")[0])
    nopunc_email_inviter = re.sub("[!@#$%^&*()-=+.,]", " ", lower_email_inviter)
    nonum_email_inviter = re.sub(r"[0-9]+", "", nopunc_email_inviter).strip()

    email_avg = (len(nonum_email_invitee) + len(nonum_email_inviter)) / 2
    if email_avg>0:
        similarity = round(
            Levenshtein.distance(nonum_email_invitee, nonum_email_inviter) / email_avg, 1
        )  # the smaller the number, the higher the similarity between two strings
    else:
        similarity=0
    return similarity


def get_similar_emails(df):
    df["similarity"] = df.apply(get_similarity_between_emails_invitee_inviter, axis=1)
    filtered_df = df[df["similarity"] < 0.4]
    get_inviter_info = filtered_df[
        ["inviter_uuid", "inviter_disable", "inviter_status", "inviter_domain"]
    ]
    get_invitee_info = filtered_df[
        ["invitee_uuid", "invitee_disable", "invitee_status", "invitee_domain"]
    ]

    get_inviter_info.rename(
        columns={
            "inviter_uuid": "driver_uuid",
            "inviter_disable": "disable",
            "inviter_status": "status",
            "inviter_domain": "domain",
        },
        inplace=True,
    )
    get_invitee_info.rename(
        columns={
            "invitee_uuid": "driver_uuid",
            "invitee_disable": "disable",
            "invitee_status": "status",
            "invitee_domain": "domain",
        },
        inplace=True,
    )

    df_fraud_drivers = pd.concat(
        [get_inviter_info, get_invitee_info], ignore_index=True
    )
    df_fraud_drivers_filter = df_fraud_drivers[df_fraud_drivers["disable"] == 0]

    df_fraud_drivers_filter = df_fraud_drivers_filter.drop_duplicates()
    df_fraud_drivers_filter["reason"] = "similar emails"

    return df_fraud_drivers_filter


def calculate_percentage_of_invitees_with_tag(df):
    fraud_and_no_fraud_info = (
        df.groupby("inviter_uuid")["invitee_disable"]
        .apply(
            lambda x: pd.Series({"non_fraud": (x == 0).sum(), "fraud": (x == 1).sum()})
        )
        .reset_index()
    )

    total_invitees = df.groupby("inviter_uuid")["invitee_uuid"].count().reset_index()
    total_invitees.rename(
        columns={"invitee_uuid": "total_amount_invitees"}, inplace=True
    )

    fraud_and_no_fraud_info = pd.merge(
        fraud_and_no_fraud_info, total_invitees, on="inviter_uuid", how="left"
    )

    fraud_df = fraud_and_no_fraud_info[fraud_and_no_fraud_info["level_1"] == "fraud"]
    fraud_df["percentage_fraud"] = (
        fraud_df["invitee_disable"] / fraud_df["total_amount_invitees"] * 100
    )

    result_df = fraud_df[["inviter_uuid", "percentage_fraud"]]

    result_df = result_df.drop_duplicates()

    return result_df


def inviter_with_x_invitees_with_tags(df):
    df_filtered = df[df["percentage_fraud"] > 30]
    return df_filtered


def get_all_drivers_consider_fraudulent_due_tag_condition(df, df_filtered):
    data = pd.merge(df_filtered, df, on="inviter_uuid", how="left")

    df_inviters = data.loc[
        :, ["inviter_uuid", "inviter_status", "inviter_disable", "inviter_domain"]
    ].copy()
    df_inviters = df_inviters.drop_duplicates()
    df_invitees = data.loc[
        :, ["invitee_uuid", "invitee_status", "invitee_disable", "invitee_domain"]
    ].copy()
    df_invitees = df_invitees.drop_duplicates()

    df_inviters.rename(
        columns={
            "inviter_uuid": "driver_uuid",
            "inviter_disable": "disable",
            "inviter_status": "status",
            "inviter_domain": "domain",
        },
        inplace=True,
    )
    df_invitees.rename(
        columns={
            "invitee_uuid": "driver_uuid",
            "invitee_disable": "disable",
            "invitee_status": "status",
            "invitee_domain": "domain",
        },
        inplace=True,
    )

    df_result = pd.concat([df_inviters, df_invitees], ignore_index=True)

    df_result = df_result.drop_duplicates()
    df_result["reason"] = "too many tagged relations"
    return df_result


def get_drivers_consider_fraudulent_due_to_amount_of_relations_with_tag(df):
    df_percentage_of_invitees_with_tag = calculate_percentage_of_invitees_with_tag(df)
    df_fraud_tag_related_with_filter = inviter_with_x_invitees_with_tags(
        df_percentage_of_invitees_with_tag
    )
    df_drivers_with_relations_with_tags = (
        get_all_drivers_consider_fraudulent_due_tag_condition(
            df, df_fraud_tag_related_with_filter
        )
    )
    return df_drivers_with_relations_with_tags


def inviter_with_tag_and_invitee_without(df):
    df[(df.inviter_disable == 1) & (df.invitee_disable == 0)]
    inviter_with_tag_and_invitee_without = df.loc[
        :, ["invitee_uuid", "invitee_disable", "invitee_status", "invitee_domain"]
    ].copy()
    inviter_with_tag_and_invitee_without.rename(
        columns={
            "invitee_uuid": "driver_uuid",
            "invitee_disable": "disable",
            "invitee_status": "status",
            "invitee_domain": "domain",
        },
        inplace=True,
    )
    inviter_with_tag_and_invitee_without[
        "reason"
    ] = "inviter with tag & invitee without"
    inviter_with_tag_and_invitee_without.drop_duplicates()
    return inviter_with_tag_and_invitee_without


def show_only_without_tag_drivers(df):
    print(df)
    print('-----------------------------------------------')
    only_without_tag_drivers = df[(df.disable == 0)]
    print(only_without_tag_drivers)
    return only_without_tag_drivers

def csv_creations(df, today):
    df.to_csv(path+"/data_updated/fraud_{}.csv".format(today), sep=",", index=False)
    df.to_csv(path+"/data_updated/today_fraud.csv".format(today), sep=",", index=False
    )


def add_info_to_csv(new_df):
    archivo_csv = path+"/data_updated/all_data.csv"
    df_existente = pd.read_csv(archivo_csv, sep=",")
    df_actualizado = pd.concat([df_existente, new_df], ignore_index=True)
    df_actualizado.to_csv(archivo_csv, index=False)


def read_fraud_drivers():
    fraud_drivers = pd.read_csv(path+"/data_updated/today_fraud.csv", sep=",")
    return fraud_drivers

def tag_driver(fraud_drivers):
    for driver in fraud_drivers["driver_uuid"]:
        if fraud_drivers.shape[0] > 0:
            add_user_tag(user_uuid=driver, tag="disable_referral")

    return

def add_user_tag(user_uuid="", tag=None):
    add_tag_template = (  # add tag
        """yab --peer-list /home/mtala/mtala_nfs/soco_ops_mobility/src/modules/hosts.json """
        """-s populous -m UserService::createUserTag """
        """-t "/home/mtala/mtala_nfs/soco_ops_mobility/src/modules/populous/populous.thrift" """
        """--request '{{"name":"{tag_name}","userUuid":"{user_uuid}","note":"{note}"}}' """
        """--header 'X-Auth-Params-Email:{email}' --header 'X-Uber-Source:yab-{ldap}' """
        """--caller 'yab-{ldap}' """
        """--timeout=30000"""
    )

    uuid_regex = re.compile(
        "[0-9a-fA-F]{8}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{4}\-[0-9a-fA-F]{12}"
    )

    success = 0
    error = 0

    uuid = user_uuid

    if not uuid_regex.search(uuid):
        print("Not a uuid : {uuid}".format(uuid=uuid))

    add_tag = add_tag_template.format(
        tag_name=tag, user_uuid=user_uuid, note="", email="mtala@uber.com", ldap="mtala"
    )
    print(add_tag)
    tagging_info = os.system(add_tag)

    if tagging_info != 0:
        print("Error with uuid: {user_uuid}".format(user_uuid=user_uuid))
        error += 1
    else:
        success += 1

    if (success + error) % 100 == 0:
        print(
            "Progress for {0}: {1} of {2} ({3:.0%})".format(
                tag, success + error, 1, (success + error) * 1.0 / 1
            )
        )

    time.sleep(0.1)

    return [success, error]



def send_email(df):
    pd.set_option("display.max_colwidth", len(max(df["reason"], key=len)))

    today = datetime.today().strftime("%Y-%m-%d")

    from_addr = "mtala@uber.com"

    to_addr = ["constanza.diaz@uber.com"]
    #to_addr = ['mtala@uber.com']

    subject = "[Fraud Referrals] {}".format(today)

    body = """<!DOCTYPE html><html><body>

    Hola Team,<br>

    <br>Les comparto información con respecto a:<br>
    <br>
    - Referral fraud in Chile. Las condiciones para taggear son las siguientes:
    <ul>
        <li>Invitee o inviter tienen fake email domain.</li>
        <li>Si inviter tiene tag entonces se tagea al invitee.</li>
        <li>Si inviter tiene sobre el 30% de invitees con tag entonces se tagea a todos (inviter e invitees).</li>
        
    </ul>
    <br>Les pido que cualquier caso me comenten. Tengan en consideración que estos datos están bajo observación para confirmar su correctitud.<br>
    <br>Gracias,<br>
    ______<br>
    Note: This email is autogenerated every time the code runs. <br>
    It is not necessary to respond but please make sure to review the data and provide feedback if necessary to mtala@uber.com</body></html>""".format(
        df.to_html(index=False, justify="center")
    )

    cc = ["daniela.monje@uber.com", "mtala@uber.com", "marina.lordello@uber.com"]
    #cc = ['mtala@uber.com']
    bcc = []

    attachments = [path+"/data_updated/today_fraud.csv"]

    helper = pypostmaster.MailHelper()

    helper.sendmail(from_addr, to_addr, subject, body, cc, bcc, attachments)


def main(df):
    df = filter_inviters_with_less_than_threshold_of_invitees(df, 10)

    df_fraud_similar_emails  = get_similar_emails(df)

    fake_domains_list = fake_domains()
    df_fraud_drivers_fake_domain = invitee_or_inviter_have_fake_domain(
        df, fake_domains_list
    )

    df_drivers_with_relations_with_tags = (
        get_drivers_consider_fraudulent_due_to_amount_of_relations_with_tag(df)
    )

    df_inviter_with_tag_and_invitee_without = inviter_with_tag_and_invitee_without(df)

    df_concat_all_fraud_drivers = pd.concat(
        [
            df_fraud_drivers_fake_domain,
            df_drivers_with_relations_with_tags,
            df_inviter_with_tag_and_invitee_without,
            df_fraud_similar_emails,
        ],
        ignore_index=True,
    )
    df_concat_all_fraud_drivers = df_concat_all_fraud_drivers.drop_duplicates()

    final_fraud_drivers = show_only_without_tag_drivers(df_concat_all_fraud_drivers)
    final_fraud_drivers = final_fraud_drivers.reset_index(drop=True)

    today = datetime.today().strftime("%Y-%m-%d")
    final_fraud_drivers["date_tag_added"] = today
    print(today)

    new_column_order = [
        "driver_uuid",
        "status",
        "disable",
        "domain",
        "reason",
        "date_tag_added",
    ]
    final_fraud_drivers = final_fraud_drivers[new_column_order]
    final_fraud_drivers = final_fraud_drivers.sort_values(
        by="driver_uuid", ascending=True
    )

    final_fraud_drivers = final_fraud_drivers.drop_duplicates(
        subset="driver_uuid", keep="last"
    )
    tag_driver(final_fraud_drivers)
    csv_creations(final_fraud_drivers, today)
    add_info_to_csv(final_fraud_drivers)

    return final_fraud_drivers


fraudReferallsDriversRaw = get_data_from_query()
data = main(fraudReferallsDriversRaw)
send_email(data)
