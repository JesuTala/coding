import pandas as pd

from scipy import stats
import sys

sys.path.append('/home/mtala/mtala_nfs/soco_ops_mobility/src/others')
from styled_table import styled_table 

path = '/home/mtala/mtala_nfs/soco_ops_mobility/scripts/risk/Fraud_RoA_3/data'

import pandas as pd
import datetime

# Definir las fechas de inicio y fin
fecha_inicio = datetime.date(2023, 12, 13)
fecha_fin = datetime.date(2024, 1, 9)

# Generar rango de fechas
rango_fechas = pd.date_range(fecha_inicio, fecha_fin)

# Crear lista para almacenar los DataFrames
lista_de_dataframes = []

# Iterar sobre el rango de fechas y leer cada archivo CSV
for fecha in rango_fechas:
    nombre_archivo = f"table_fraud_{fecha.strftime('%Y-%m-%d')}.csv"
    try:
        df = pd.read_csv(f'{path}/{nombre_archivo}')
        lista_de_dataframes.append(df)
    except FileNotFoundError:
        print(f"No se encontró el archivo {nombre_archivo}")

# Unir todos los DataFrames en uno solo
dataframe_unido = pd.concat(lista_de_dataframes, ignore_index=True)
df_sin_duplicados = dataframe_unido.drop_duplicates(subset=['driver_uuid'])

# Opcional: Guardar el DataFrame unido en un nuevo archivo CSV
df_sin_duplicados.to_csv(f'{path}/new_data/joined_df.csv', index=False)
