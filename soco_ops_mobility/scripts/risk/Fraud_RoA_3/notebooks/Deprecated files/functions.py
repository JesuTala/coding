def small_enough_median_trip_distances(df,total_life_trips,threshold):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>30:
            if row['median_distance_km'] <= threshold:
                df.loc[index, 'only_fraud_median_distance'] = 1
            else:
                df.loc[index, 'only_fraud_median_distance'] = 0
        else:
                df.loc[index, 'only_fraud_median_distance'] = 0

def margin_cases(df,total_life_trips):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>70:
            if 1.5<row['median_distance_km'] <= 2.4 and row['unique_riders_rate'] <=0.75:
                df.loc[index, 'fraud_margin_cases'] = 1
            else:
                df.loc[index, 'fraud_margin_cases'] = 0
        else:
                df.loc[index, 'fraud_margin_cases'] = 0


def small_distance_only(df,total_life_trips):
    for index, row in df.iterrows():
        if 30<row['total_life_trips']<total_life_trips and row['last_trips']>70:
            if  row['median_distance_km'] <= 1.5 and row['cash_trip_rate']> 0.97:
                df.loc[index, 'small_distance_only'] = 1
            else:
                df.loc[index, 'small_distance_only'] = 0
        else:
                df.loc[index, 'small_distance_only'] = 0
