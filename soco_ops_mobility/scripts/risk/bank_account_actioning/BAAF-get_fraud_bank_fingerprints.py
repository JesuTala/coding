import pandas as pd

# Import helpers
import sys
sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/src/')
from modules.querybuilder import QueryBuilder

# define global variables
qb = QueryBuilder(consumer_name='soco_ops', interactive=True)


df = qb.execute_query_from_report(report_id_str="86oAezeIN")
df.to_csv('./soco_fraudulent_fingerprints.csv', index=False)