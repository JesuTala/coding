from script import run_query


## TODO: ------ OJOOO ----- PARA USAR ESTE SCRIPT HAY QUE COPIAR LA FUNCION Y PEGARLO EN SCRIPT

all_riders = run_query() 
median = all_riders['amount_same_price_as_before'].median()
moda = all_riders['amount_same_price_as_before'].mode()

print(median)
print(moda)
    # Definir los intervalos
bins = [10, 60, 110, 200, float('inf')]

# Usar cut para dividir los datos en los intervalos
#all_riders['rango'] = pd.cut(all_riders['amount_same_price_as_before'], bins, right=False)

# Usar value_counts para contar la cantidad de personas en cada rango
#conteo_rangos = all_riders['rango'].value_counts().sort_index()

# Mostrar los resultados
#print(conteo_rangos)

# Suponiendo que este es tu DataFrame
# df = ...

def all_riders():
    all_riders = run_query() 
    median = all_riders['amount_same_price_as_before'].median() #0 
    moda = all_riders['amount_same_price_as_before'].mode() # 0
    promedio = all_riders['amount_same_price_as_before'].mean() #0.68 
    print(median)
    print(moda)
    print(promedio)
def intervalos_cantidad_trips():
    all_riders = run_query() 

    bins_cantidad_trips = [10, 60, 110, 200, float('inf')]

    # Categorizar la columna de compras
    all_riders['trips'] = pd.cut(all_riders['last_trips'], bins_cantidad_trips, right=False, labels=['10-60', '60-110', '110-200', '200+'])
    conteo_rangos = all_riders['trips'].value_counts().sort_index()
    # Mostrar los resultados
    print(conteo_rangos)

def rango_tips_vs_rango_same_price():
    all_riders = run_query() 

    bins_cantidad_precios_similares = [0,1,2, 4,6,8,float('inf')]

    bins_cantidad_trips = [10, 60, 110, 200, float('inf')]

    # Categorizar la columna de compras
    all_riders['rango_trips'] = pd.cut(all_riders['last_trips'], bins_cantidad_trips, right=False, labels=['10-60', '60-110', '110-200', '200+'])

    # Categorizar la columna de sexo
    all_riders['rango_same_price'] = pd.cut(all_riders['amount_same_price_as_before'], bins_cantidad_precios_similares, right=False, labels=['0','1','2-3', '4-5','6-7','8+'])

    # Agrupar por las categorías de sexo y compras, y contar la cantidad de personas en cada combinación de categorías
    resultado = all_riders.groupby(['rango_same_price', 'rango_trips']).size().unstack().fillna(0).astype(int)

    # Mostrar los resultados
    print(resultado)


def rango_tips_vs_mediana_KM():
    all_riders = run_query() 

    mediana = [0,0.5,1,1.5,2,2.5,3,float('inf')]

    bins_cantidad_trips = [10, 60, 110, 200, float('inf')]

    # Categorizar la columna de compras
    all_riders['rango_trips'] = pd.cut(all_riders['last_trips'], bins_cantidad_trips, right=False, labels=['10-60', '60-110', '110-200', '200+'])

    # Categorizar la columna de sexo
    all_riders['rango_mediana'] = pd.cut(all_riders['median_distance_km'], mediana, right=False, labels=['0-0.5','0.5-1','1-1.5','1.5-2','2-2.5','2.5-3','3+'])

    # Agrupar por las categorías de sexo y compras, y contar la cantidad de personas en cada combinación de categorías
    resultado = all_riders.groupby(['rango_mediana', 'rango_trips']).size().unstack().fillna(0).astype(int)
    print(resultado)

def rango_tips_vs_median_TIEMPO():
    all_riders = run_query() 

    mediana = [0,2,4,6,8,10,12,float('inf')]

    bins_cantidad_trips = [10, 60, 110, 200, float('inf')]

    # Categorizar la columna de compras
    all_riders['rango_trips'] = pd.cut(all_riders['last_trips'], bins_cantidad_trips, right=False, labels=['10-60', '60-110', '110-200', '200+'])

    # Categorizar la columna de sexo
    all_riders['rango_tiempo'] = pd.cut(all_riders['median_min_duration'], mediana, right=False, labels=['0-2','2-4','4-6','6-8','8-10','10-12','12+'])

    # Agrupar por las categorías de sexo y compras, y contar la cantidad de personas en cada combinación de categorías
    resultado = all_riders.groupby(['rango_tiempo', 'rango_trips']).size().unstack().fillna(0).astype(int)
    print(resultado)

def medianas():
    df = run_query() 
    tm = df['median_min_duration'].median()#10.433
    dist= df['last_trips'].median() #4.1
    price= df['amount_same_price_as_before'].median() #0.0
    dist  = df['median_distance_km'].median() #4.1
    print(tm)
    print(dist)
    print(price)
    print(dist)

def percentiles():
    percentiles = data_drivers_df.quantile([0.25, 0.5, 0.75])
    print(percentiles)
    
def correlaciones():
      #correlacion = all_riders['last_trips'].corr(all_riders['median_min_duration']) # -0.1 no es una corr fuerte, a medida q uno aumenta el otro disminuye
    # correlacion = all_riders['last_trips'].corr(all_riders['amount_same_price_as_before']) # 0.34
    # correlacion = all_riders['last_trips'].corr(all_riders['median_distance_km']) #-0.09
    # correlacion = all_riders['last_trips'].corr(all_riders['num_repeated_drivers']) #0.667
    # correlacion = all_riders['last_trips'].corr(all_riders['trips_with_rejected_drivers']) #0.1215
    #print(correlacion) 
    pass