WITH cities AS (
    SELECT 
        dc.country_name
        , dc.country_id
        , dc.city_name
        , dc.city_id
    FROM dwh.dim_city dc
    WHERE TRUE
        AND mega_region IN ('LatAm')
        AND region = 'LatAm - South Cone'
        AND is_operational = TRUE 
)

, drivers AS (
    SELECT
        dd.driver_uuid
        , dc.city_name
        , dc.country_name
        , dd.driver_flow
        , dd.status
    FROM cities dc
        JOIN dwh.dim_driver dd ON dc.city_id = dd.partner_city_id
    WHERE TRUE
        AND driver_flow IN ('Commute', 'P2P', 'Suburbs', 'Fleet', 'Taxi', 'SUV', 'Black')  -- rides LOB
        AND status = 'Active'
        AND driver_uuid IN {driver_uuids}
)

select * from drivers