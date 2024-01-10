#!/usr/bin/env python3

"""
This script get all the Bank Fingerprints of Faudsters in SoCo
and export them to a csb file
"""

__authors__ = ["@dsapunar"]
__copyright__ = "Copyright 2021, Uber Rides LatAm"
__credits__ = ["@dsapunar", "@matthieu.kuentz", "@csar.mendoza"]

__version__ = "0.1"
__maintainer__ = "@dsapunar"
__email__ = "dsapunar@uber.com"
__status__ = "Testing"



from querybuilder import QueryBuilder
import pandas as pd

if __name__ == "__main__":
    qb = QueryBuilder()
    df = qb.execute_query_from_report(report_id_str="86oAezeIN")
    df.to_csv('./soco_fraudulent_fingerprints.csv', index=False)