import os
from datetime import datetime, timedelta

date_monday = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime(format='%Y_%m_%d')   # monday

path_csv = '/home/fhohlberg/fhohlberg_nfs/unlocking_CC/APU/NEW Cash Lock Script/prev_week_{}.csv'.format(date_monday)
dir_out_csvs = '/home/fhohlberg/fhohlberg_nfs/unlocking_CC/APU/NEW Cash Lock Script/tags/'

if os.path.exists(path_csv) and os.path.exists(dir_out_csvs):
    os.system("python /home/fhohlberg/fhohlberg_nfs/unlocking_CC/tagger/tagger.py '{}' '{}'".format(path_csv, dir_out_csvs))
else:
    print('Error: path {} or {} not found.'.format(path_csv, dir_out_csvs))
