CREATE DATABASE urbanpulse_nyc;

USE urbanpulse_nyc;

CREATE TABLE nyc_311_stage (
    unique_key VARCHAR(30),
    created_date VARCHAR(50),
    agency VARCHAR(50),
    complaint_type VARCHAR(255),
    descriptor VARCHAR(255),
    borough VARCHAR(100),
    status VARCHAR(100),
    latitude VARCHAR(50),
    longitude VARCHAR(50),
    closed_date VARCHAR(50)
);
DESCRIBE nyc_311_stage;

SELECT COUNT(*) AS total_records
FROM nyc_311_stage;

SHOW CREATE TABLE nyc_311_stage;

SET GLOBAL local_infile = 1;

SHOW GLOBAL VARIABLES LIKE 'local_infile';

TRUNCATE TABLE nyc_311_stage;

LOAD DATA LOCAL INFILE
'C:/Users/Administrator/Downloads/nyc311__100000_records(1).csv'
INTO TABLE nyc_311_stage
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS
(
    unique_key,
    created_date,
    agency,
    complaint_type,
    descriptor,
    borough,
    status,
    latitude,
    longitude,
    closed_date
);

SELECT * FROM nyc_311_stage;

#Total distinct request volume
SELECT COUNT(DISTINCT unique_key) AS total_distinct_requests
FROM nyc_311_stage;

#Top 10 complaint categories by count
SELECT complaint_type,COUNT(*) AS total_complaints
FROM nyc_311_stage
GROUP BY complaint_type
ORDER BY total_complaints DESC
LIMIT 10;

#Agency workload distribution
SELECT agency,COUNT(*) AS total_requests
FROM nyc_311_stage
GROUP BY agency
ORDER BY total_requests DESC;

#Request volume by borough
SELECT borough,COUNT(*) AS total_requests
FROM nyc_311_stage
GROUP BY borough
ORDER BY total_requests DESC;

#Monthly request trend
SELECT DATE_FORMAT(STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),'%Y-%m') AS request_month,COUNT(*) AS total_requests
FROM nyc_311_stage
GROUP BY request_month
ORDER BY request_month;

#Demand by weekday and hour
SELECT
    DAYNAME(
        STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s')
    ) AS request_day,

    HOUR(
        STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s')
    ) AS request_hour,

    COUNT(*) AS total_requests

FROM nyc_311_stage

GROUP BY request_day, request_hour

ORDER BY total_requests DESC;

#Distribution of recorded request statuses
SELECT
    status,
    COUNT(*) AS total_requests,
    ROUND(
        COUNT(*) * 100.0 / (SELECT COUNT(*) FROM nyc_311_stage),
        2
    ) AS percentage
FROM nyc_311_stage
GROUP BY status
ORDER BY total_requests DESC;

#Descriptive statistics for valid resolution durations
SELECT
    COUNT(*) AS valid_requests,

    ROUND(AVG(resolution_hours), 2) AS average_hours,

    MIN(resolution_hours) AS minimum_hours,

    MAX(resolution_hours) AS maximum_hours,

    ROUND(STDDEV(resolution_hours), 2) AS standard_deviation_hours

FROM (
    SELECT
        TIMESTAMPDIFF(
            SECOND,
            STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),
            STR_TO_DATE(closed_date, '%Y-%m-%dT%H:%i:%s')
        ) / 3600.0 AS resolution_hours

    FROM nyc_311_stage

    WHERE created_date IS NOT NULL
      AND created_date <> ''
      AND closed_date IS NOT NULL
      AND closed_date <> ''
) AS resolution_data

WHERE resolution_hours >= 0;

#Median resolution duration by complaint category
WITH resolution_data AS (
    SELECT
        complaint_type,
        TIMESTAMPDIFF(
            SECOND,
            STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),
            STR_TO_DATE(closed_date, '%Y-%m-%dT%H:%i:%s')
        ) / 3600.0 AS resolution_hours
    FROM nyc_311_stage
    WHERE created_date IS NOT NULL
      AND created_date <> ''
      AND closed_date IS NOT NULL
      AND closed_date <> ''
),

ranked_data AS (
    SELECT
        complaint_type,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY complaint_type
            ORDER BY resolution_hours
        ) AS row_num,
        COUNT(*) OVER (
            PARTITION BY complaint_type
        ) AS total_rows
    FROM resolution_data
    WHERE resolution_hours >= 0
)

SELECT
    complaint_type,
    ROUND(AVG(resolution_hours), 2) AS median_resolution_hours
FROM ranked_data
WHERE row_num IN (
    FLOOR((total_rows + 1) / 2),
    FLOOR((total_rows + 2) / 2)
)
GROUP BY complaint_type
ORDER BY median_resolution_hours DESC;

#Median resolution duration by agency
WITH resolution_data AS (
    SELECT
        agency,
        TIMESTAMPDIFF(
            SECOND,
            STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),
            STR_TO_DATE(closed_date, '%Y-%m-%dT%H:%i:%s')
        ) / 3600.0 AS resolution_hours
    FROM nyc_311_stage
    WHERE created_date IS NOT NULL
      AND created_date <> ''
      AND closed_date IS NOT NULL
      AND closed_date <> ''
),

ranked_data AS (
    SELECT
        agency,
        resolution_hours,
        ROW_NUMBER() OVER (
            PARTITION BY agency
            ORDER BY resolution_hours
        ) AS row_num,
        COUNT(*) OVER (
            PARTITION BY agency
        ) AS total_rows
    FROM resolution_data
    WHERE resolution_hours >= 0
)

SELECT
    agency,
    ROUND(AVG(resolution_hours), 2) AS median_resolution_hours
FROM ranked_data
WHERE row_num IN (
    FLOOR((total_rows + 1) / 2),
    FLOOR((total_rows + 2) / 2)
)
GROUP BY agency
ORDER BY median_resolution_hours DESC;

#IQR-based outlier investigation
WITH resolution_data AS (
    SELECT
        TIMESTAMPDIFF(
            SECOND,
            STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),
            STR_TO_DATE(closed_date, '%Y-%m-%dT%H:%i:%s')
        ) / 3600.0 AS resolution_hours
    FROM nyc_311_stage
    WHERE created_date IS NOT NULL
      AND created_date <> ''
      AND closed_date IS NOT NULL
      AND closed_date <> ''
),

quartiles AS (
    SELECT
        resolution_hours,
        CUME_DIST() OVER (
            ORDER BY resolution_hours
        ) AS percentile_rank
    FROM resolution_data
    WHERE resolution_hours >= 0
),

iqr_values AS (
    SELECT
        MIN(CASE WHEN percentile_rank >= 0.25
            THEN resolution_hours END) AS q1,

        MIN(CASE WHEN percentile_rank >= 0.75
            THEN resolution_hours END) AS q3
    FROM quartiles
),

limits AS (
    SELECT
        q1,
        q3,
        q3 - q1 AS iqr,
        q1 - 1.5 * (q3 - q1) AS lower_limit,
        q3 + 1.5 * (q3 - q1) AS upper_limit
    FROM iqr_values
)

SELECT
    COUNT(*) AS total_valid_records,

    SUM(
        CASE
            WHEN r.resolution_hours < l.lower_limit
              OR r.resolution_hours > l.upper_limit
            THEN 1
            ELSE 0
        END
    ) AS outlier_count,

    ROUND(MAX(l.q1), 2) AS q1_hours,
    ROUND(MAX(l.q3), 2) AS q3_hours,
    ROUND(MAX(l.iqr), 2) AS iqr_hours,
    ROUND(MAX(l.lower_limit), 2) AS lower_limit_hours,
    ROUND(MAX(l.upper_limit), 2) AS upper_limit_hours

FROM resolution_data r
CROSS JOIN limits l
WHERE r.resolution_hours >= 0;

#Resolution-time skewness and distribution
WITH resolution_data AS (
    SELECT
        TIMESTAMPDIFF(
            SECOND,
            STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),
            STR_TO_DATE(closed_date, '%Y-%m-%dT%H:%i:%s')
        ) / 3600.0 AS resolution_hours
    FROM nyc_311_stage
    WHERE created_date IS NOT NULL
      AND created_date <> ''
      AND closed_date IS NOT NULL
      AND closed_date <> ''
),

stats AS (
    SELECT
        COUNT(*) AS total_records,
        AVG(resolution_hours) AS mean_hours,
        STDDEV_POP(resolution_hours) AS std_hours
    FROM resolution_data
    WHERE resolution_hours >= 0
)

SELECT
    MAX(s.total_records) AS total_records,
    ROUND(MAX(s.mean_hours), 2) AS mean_hours,
    ROUND(MAX(s.std_hours), 2) AS std_deviation_hours,
    ROUND(
        AVG(
            POW(
                (r.resolution_hours - s.mean_hours)
                / NULLIF(s.std_hours, 0),
                3
            )
        ),
        3
    ) AS skewness
FROM resolution_data r
CROSS JOIN stats s
WHERE r.resolution_hours >= 0;

#Geographic complaint concentration using usable coordinates or borough summaries
SELECT
    ROUND(latitude, 2) AS latitude,
    ROUND(longitude, 2) AS longitude,
    COUNT(*) AS total_complaints
FROM nyc_311_stage
WHERE latitude IS NOT NULL
  AND latitude <> ''
  AND longitude IS NOT NULL
  AND longitude <> ''
  AND CAST(latitude AS DECIMAL(10,6)) BETWEEN 40 AND 42
  AND CAST(longitude AS DECIMAL(10,6)) BETWEEN -75 AND -73
GROUP BY
    ROUND(latitude, 2),
    ROUND(longitude, 2)
ORDER BY total_complaints DESC
LIMIT 20;

#Recorded closure-rate comparison
SELECT
    borough,
    COUNT(*) AS total_requests,

    SUM(
        CASE
            WHEN LOWER(TRIM(status)) = 'closed'
            THEN 1
            ELSE 0
        END
    ) AS closed_requests,

    ROUND(
        SUM(
            CASE
                WHEN LOWER(TRIM(status)) = 'closed'
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS closure_rate_percentage

FROM nyc_311_stage
GROUP BY borough
ORDER BY closure_rate_percentage DESC;

#Categories with both high request volume and long median resolution duration
WITH resolution_data AS (
    SELECT
        complaint_type,

        TIMESTAMPDIFF(
            SECOND,
            STR_TO_DATE(created_date, '%Y-%m-%dT%H:%i:%s'),
            STR_TO_DATE(closed_date, '%Y-%m-%dT%H:%i:%s')
        ) / 3600.0 AS resolution_hours

    FROM nyc_311_stage

    WHERE created_date IS NOT NULL
      AND created_date <> ''
      AND closed_date IS NOT NULL
      AND closed_date <> ''
),

ranked_data AS (
    SELECT
        complaint_type,
        resolution_hours,

        ROW_NUMBER() OVER (
            PARTITION BY complaint_type
            ORDER BY resolution_hours
        ) AS row_num,

        COUNT(*) OVER (
            PARTITION BY complaint_type
        ) AS total_rows

    FROM resolution_data
    WHERE resolution_hours >= 0
),

median_data AS (
    SELECT
        complaint_type,
        AVG(resolution_hours) AS median_resolution_hours

    FROM ranked_data

    WHERE row_num IN (
        FLOOR((total_rows + 1) / 2),
        FLOOR((total_rows + 2) / 2)
    )

    GROUP BY complaint_type
),

volume_data AS (
    SELECT
        complaint_type,
        COUNT(*) AS total_requests

    FROM nyc_311_stage

    GROUP BY complaint_type
)

SELECT
    v.complaint_type,
    v.total_requests,
    ROUND(m.median_resolution_hours, 2)
        AS median_resolution_hours

FROM volume_data v

INNER JOIN median_data m
    ON v.complaint_type = m.complaint_type

ORDER BY
    v.total_requests DESC,
    m.median_resolution_hours DESC;