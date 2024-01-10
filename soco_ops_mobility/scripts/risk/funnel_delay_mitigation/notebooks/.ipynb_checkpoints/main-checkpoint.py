from funnel_delay_script_v1 import main_get_drivers
from change_status_drivers_v1 import main_change_status,read_stuck_drivers
import pandas as pd

main_get_drivers('APU')
main_get_drivers('CL')
#main_change_status()

