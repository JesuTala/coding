WITH drivers_base AS (
    -- Get all drivers sigend up last year
    SELECT
        dd.driver_uuid
    
        -- Geo data
        , dc.country_id AS signup_country_id
        , dc.country_name AS signup_country_name
        , dd.signup_city_id
        , dc.city_name AS signup_city_name
        
        -- Pii data
        , dd.firstname
        , dd.lastname
        , dd.contact_number
        , dd.email
        , dd.signup_timestamp

        -- Transactional data
        , DATE_DIFF('day', dd.signup_timestamp, CURRENT_DATE) as days_from_su
        , dd.lifetime_completed_trips
        , dd.status
    FROM dwh.dim_driver dd
        JOIN dwh.dim_city dc ON  dd.signup_city_id = dc.city_id
    WHERE TRUE
        AND dc.mega_region = 'LatAm'
        AND dc.region = 'LatAm - South Cone'
        AND dd.driver_flow IN ('Commute', 'Fleet', 'Taxi', 'SUV', 'Black', 'Suburbs', 'P2P')
        AND dd.signup_timestamp > NOW() - INTERVAL '90' day  -- This is just an arbitrary threshold - driver signup before 365 days
        AND dd.status IN ('Active', 'Waitlisted (Auto-Reactivation)')
)

, already_tagged AS (
  SELECT
    DISTINCT ds.driver_uuid
    , name
  FROM drivers_base ds
    JOIN raw_etl_data.api_user_tags t ON ds.driver_uuid = t.user_uuid
  WHERE TRUE
    AND name = 'latam_risk_dup_bank_fingerprint_action'
    AND deleted_at is null
)

SELECT 
    dfb.*
    , cppt.token_value
FROM drivers_base dfb
    JOIN money.caribbean_payment_profile_tokens cppt ON dfb.driver_uuid = cppt.entity_uuid
        LEFT JOIN already_tagged at on at.driver_uuid = dfb.driver_uuid
WHERE TRUE
    AND cppt.token_value IN {fingerprints}
    AND cppt.token_type = 'FINGERPRINT'
    AND name IS NULL