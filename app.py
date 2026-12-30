import streamlit as st
from streamlit_option_menu import option_menu
import pymysql
import pandas as pd

# Page configuration
st.set_page_config(
    page_title="UrbanPulse NYC",
    page_icon="🏙️",
    layout="wide"
)

# MySQL connection
def get_connection():
    return pymysql.connect(
        host="localhost",
        port=3306,
        user= "root",
        password="priyadharshini",
        database= "urbanpulse_nyc"
    )

st.title("🏙️ UrbanPulse NYC")
st.write("NYC 311 Service Request Analysis Dashboard")

# Sidebar menu
with st.sidebar:
    selected = option_menu(
        "Main Menu",
        ["Home", "Visualizations", "Queries"],
        icons=["house", "bar-chart", "database"],
        menu_icon="cast",
        default_index=0
    )


if selected == "Home":
    st.title("Welcome to UrbanPulse NYC!")
    st.write("NYC 311 Service Request Analysis Dashboard")

    conn = get_connection()

    query = """
        SELECT
            unique_key,
            status,
            created_date,
            closed_date,
            borough,
            complaint_type
        FROM nyc_311_stage
    """

    df = pd.read_sql(query, conn)
    conn.close()


    # Convert date columns
    df["created_date"] = pd.to_datetime(
        df["created_date"], errors="coerce"
    )

    df["closed_date"] = pd.to_datetime(
        df["closed_date"], errors="coerce"
    )

    # Interactive Filters
    st.divider()
    st.subheader("Filter NYC 311 Requests")

    col1, col2, col3 = st.columns(3)

    with col1:
        borough_options = sorted(
            df["borough"].dropna().unique().tolist()
        )
        selected_boroughs = st.multiselect(
            "Select Borough",
            borough_options,
            placeholder="All Boroughs"
        )

    with col2:
        complaint_options = sorted(
            df["complaint_type"].dropna().unique().tolist()
        )
        selected_complaints = st.multiselect(
            "Select Complaint Type",
            complaint_options,
            placeholder="All Complaint Types"
        )

    with col3:
        min_date = df["created_date"].min().date()
        max_date = df["created_date"].max().date()

        selected_dates = st.date_input(
            "Select Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date
        )

    # Apply filters
    if selected_boroughs:
        df = df[df["borough"].isin(selected_boroughs)]

    if selected_complaints:
        df = df[
            df["complaint_type"].isin(selected_complaints)
        ]

    if len(selected_dates) == 2:
        start_date, end_date = selected_dates

        df = df[
            (df["created_date"].dt.date >= start_date)
            & (df["created_date"].dt.date <= end_date)
        ]


    # Total distinct requests
    total_requests = df["unique_key"].nunique()


    # Recorded closure and open requests
    closed_mask = (
        df["status"].astype(str).str.strip().str.lower() == "closed"
    )

    closed_count = closed_mask.sum()
    open_requests = len(df) - closed_count

    closure_rate = (
        closed_count / len(df) * 100 if len(df) > 0 else 0
    )

    # Convert date columns
    df["created_date"] = pd.to_datetime(
        df["created_date"], errors="coerce"
    )

    df["closed_date"] = pd.to_datetime(
        df["closed_date"], errors="coerce"
    )

    # Calculate resolution duration in hours
    df["resolution_hours"] = (
        df["closed_date"] - df["created_date"]
    ).dt.total_seconds() / 3600

    # Keep only valid resolution durations
    valid_resolution = df[
        df["resolution_hours"].notna()
        & (df["resolution_hours"] >= 0)
    ]

    # Median resolution duration
    median_resolution = (
        valid_resolution["resolution_hours"].median()
        if not valid_resolution.empty else 0
    )

    # Percentage of valid resolutions above 72 hours
    over_72_count = (
        valid_resolution["resolution_hours"] > 72
    ).sum()

    over_72_percentage = (
        over_72_count / len(valid_resolution) * 100
        if len(valid_resolution) > 0 else 0
    )

    # Display five KPI cards
    st.subheader("Five Dashboard KPIs")

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total Requests",
        f"{total_requests:,}"
    )

    col2.metric(
        "Recorded Closure",
        f"{closure_rate:.2f}%"
    )

    col3.metric(
        "Open Requests",
        f"{open_requests:,}"
    )

    col4.metric(
        "Median Resolution",
        f"{median_resolution:.2f} hrs"
    )

    col5.metric(
        "Over 72 Hours",
        f"{over_72_percentage:.2f}%")

        # KPI Visual Indicators
    st.subheader("KPI Performance Overview")

    col1, col2 = st.columns(2)

    with col1:
        st.write("Recorded Closure Rate")
        st.progress(closure_rate / 100)
        st.caption(f"{closure_rate:.2f}% of requests are closed")

    with col2:
        st.write("Requests Taking Over 72 Hours")
        st.progress(over_72_percentage / 100)
        st.caption(f"{over_72_percentage:.2f}% of valid resolutions")

    st.divider()
    st.header("NYC 311 Data Visualizations")

    # Daily Request Trend
    st.subheader("Daily NYC 311 Request Trend")

    daily_requests = (
        df.dropna(subset=["created_date"])
        .set_index("created_date")
        .resample("D")
        .size()
    )

    st.area_chart(
        daily_requests,
        color="#4DA8DA",
        height=350
    )

elif selected == "Visualizations":
    st.title("NYC 311 Visualizations")

    conn = get_connection()

    # 1. Complaint categories
    df1 = pd.read_sql("""
        SELECT complaint_type, COUNT(*) AS total_requests
        FROM nyc_311_stage
        GROUP BY complaint_type
        ORDER BY total_requests DESC
        LIMIT 10
    """, conn)

    st.subheader("Top 10 Complaint Categories")
    st.bar_chart(
        df1.set_index("complaint_type")["total_requests"]
    )

    # 2. Borough-wise requests
    df2 = pd.read_sql("""
        SELECT borough, COUNT(*) AS total_requests
        FROM nyc_311_stage
        GROUP BY borough
        ORDER BY total_requests DESC
    """, conn)

    st.subheader("Requests by Borough")
    st.bar_chart(
        df2.set_index("borough")["total_requests"]
    )

    # 3. Request status
    df3 = pd.read_sql("""
        SELECT status, COUNT(*) AS total_requests
        FROM nyc_311_stage
        GROUP BY status
        ORDER BY total_requests DESC
    """, conn)

    st.subheader("Request Status Distribution")
    st.bar_chart(
        df3.set_index("status")["total_requests"]
    )

    conn.close()


elif selected == "Queries":

    st.title("NYC 311 SQL Analysis - 15 Tasks")

    conn = None

    try:
        conn = get_connection()

        # Date conversion expressions
        created = """
            STR_TO_DATE(
                LEFT(NULLIF(created_date, ''), 19),
                '%Y-%m-%dT%H:%i:%s'
            )
        """

        closed = """
            STR_TO_DATE(
                LEFT(NULLIF(closed_date, ''), 19),
                '%Y-%m-%dT%H:%i:%s'
            )
        """

        resolution = f"""
            TIMESTAMPDIFF(
                SECOND,
                {created},
                {closed}
            ) / 3600.0
        """

        # 15 SQL Tasks
        queries = {

            "1. Total Distinct Request Volume": """
                SELECT COUNT(DISTINCT unique_key) AS total_requests
                FROM nyc_311_stage
            """,

            "2. Top 10 Complaint Categories": """
                SELECT complaint_type,
                       COUNT(*) AS total_requests
                FROM nyc_311_stage
                GROUP BY complaint_type
                ORDER BY total_requests DESC
                LIMIT 10
            """,

            "3. Agency Workload Distribution": """
                SELECT agency,
                       COUNT(*) AS total_requests
                FROM nyc_311_stage
                GROUP BY agency
                ORDER BY total_requests DESC
            """,

            "4. Request Volume by Borough": """
                SELECT borough,
                       COUNT(*) AS total_requests
                FROM nyc_311_stage
                GROUP BY borough
                ORDER BY total_requests DESC
            """,

            "5. Monthly Request Trend": f"""
                SELECT
                    DATE_FORMAT({created}, '%Y-%m') AS request_month,
                    COUNT(*) AS total_requests
                FROM nyc_311_stage
                WHERE {created} IS NOT NULL
                GROUP BY request_month
                ORDER BY request_month
            """,

            "6. Demand by Weekday and Hour": f"""
                SELECT
                    DAYOFWEEK({created}) AS weekday_number,
                    DAYNAME({created}) AS weekday_name,
                    HOUR({created}) AS request_hour,
                    COUNT(*) AS total_requests
                FROM nyc_311_stage
                WHERE {created} IS NOT NULL
                GROUP BY weekday_number, weekday_name, request_hour
                ORDER BY weekday_number, request_hour
            """,

            "7. Request Status Distribution": """
                SELECT status,
                       COUNT(*) AS total_requests
                FROM nyc_311_stage
                GROUP BY status
                ORDER BY total_requests DESC
            """,

            "8. Descriptive Statistics of Resolution Duration": f"""
                SELECT {resolution} AS resolution_hours
                FROM nyc_311_stage
                WHERE {created} IS NOT NULL
                  AND {closed} IS NOT NULL
                  AND {resolution} >= 0
            """,

            "9. Median Resolution by Complaint Category": f"""
                WITH resolution_data AS (
                    SELECT complaint_type,
                           {resolution} AS resolution_hours
                    FROM nyc_311_stage
                    WHERE {created} IS NOT NULL
                      AND {closed} IS NOT NULL
                      AND {resolution} >= 0
                ),
                ranked_data AS (
                    SELECT
                        complaint_type,
                        resolution_hours,
                        ROW_NUMBER() OVER (
                            PARTITION BY complaint_type
                            ORDER BY resolution_hours
                        ) AS rn,
                        COUNT(*) OVER (
                            PARTITION BY complaint_type
                        ) AS total_rows
                    FROM resolution_data
                )
                SELECT
                    complaint_type,
                    ROUND(AVG(resolution_hours), 2)
                        AS median_resolution_hours
                FROM ranked_data
                WHERE rn IN (
                    FLOOR((total_rows + 1) / 2),
                    FLOOR((total_rows + 2) / 2)
                )
                GROUP BY complaint_type
                ORDER BY median_resolution_hours DESC
            """,

            "10. Median Resolution by Agency": f"""
                WITH resolution_data AS (
                    SELECT agency,
                           {resolution} AS resolution_hours
                    FROM nyc_311_stage
                    WHERE {created} IS NOT NULL
                      AND {closed} IS NOT NULL
                      AND {resolution} >= 0
                ),
                ranked_data AS (
                    SELECT
                        agency,
                        resolution_hours,
                        ROW_NUMBER() OVER (
                            PARTITION BY agency
                            ORDER BY resolution_hours
                        ) AS rn,
                        COUNT(*) OVER (
                            PARTITION BY agency
                        ) AS total_rows
                    FROM resolution_data
                )
                SELECT
                    agency,
                    ROUND(AVG(resolution_hours), 2)
                        AS median_resolution_hours
                FROM ranked_data
                WHERE rn IN (
                    FLOOR((total_rows + 1) / 2),
                    FLOOR((total_rows + 2) / 2)
                )
                GROUP BY agency
                ORDER BY median_resolution_hours DESC
            """,

            "11. IQR Based Outlier Investigation": f"""
                SELECT {resolution} AS resolution_hours
                FROM nyc_311_stage
                WHERE {created} IS NOT NULL
                  AND {closed} IS NOT NULL
                  AND {resolution} >= 0
            """,

            "12. Resolution Time Skewness and Distribution": f"""
                SELECT {resolution} AS resolution_hours
                FROM nyc_311_stage
                WHERE {created} IS NOT NULL
                  AND {closed} IS NOT NULL
                  AND {resolution} >= 0
            """,

            "13. Geographic Complaint Concentration": """
                SELECT
                    CAST(latitude AS DECIMAL(10,6)) AS latitude,
                    CAST(longitude AS DECIMAL(10,6)) AS longitude,
                    COUNT(*) AS total_requests
                FROM nyc_311_stage
                WHERE latitude IS NOT NULL
                  AND longitude IS NOT NULL
                  AND latitude <> ''
                  AND longitude <> ''
                  AND CAST(latitude AS DECIMAL(10,6))
                      BETWEEN -90 AND 90
                  AND CAST(longitude AS DECIMAL(10,6))
                      BETWEEN -180 AND 180
                GROUP BY latitude, longitude
                ORDER BY total_requests DESC
            """,

            "14. Recorded Closure Rate by Borough": """
                SELECT
                    borough,
                    COUNT(*) AS total_requests,
                    SUM(
                        CASE
                            WHEN LOWER(TRIM(status)) = 'closed'
                            THEN 1 ELSE 0
                        END
                    ) AS closed_requests,
                    ROUND(
                        SUM(
                            CASE
                                WHEN LOWER(TRIM(status)) = 'closed'
                                THEN 1 ELSE 0
                            END
                        ) * 100.0 / COUNT(*), 2
                    ) AS closure_rate
                FROM nyc_311_stage
                GROUP BY borough
                ORDER BY closure_rate DESC
            """,

            "15. High Volume Categories with Long Resolution Time": f"""
                WITH resolution_data AS (
                    SELECT
                        complaint_type,
                        {resolution} AS resolution_hours
                    FROM nyc_311_stage
                    WHERE {created} IS NOT NULL
                      AND {closed} IS NOT NULL
                      AND {resolution} >= 0
                ),
                ranked_data AS (
                    SELECT
                        complaint_type,
                        resolution_hours,
                        ROW_NUMBER() OVER (
                            PARTITION BY complaint_type
                            ORDER BY resolution_hours
                        ) AS rn,
                        COUNT(*) OVER (
                            PARTITION BY complaint_type
                        ) AS total_rows
                    FROM resolution_data
                ),
                median_data AS (
                    SELECT
                        complaint_type,
                        AVG(resolution_hours) AS median_resolution_hours
                    FROM ranked_data
                    WHERE rn IN (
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
                    m.median_resolution_hours DESC
                LIMIT 15
            """
        }

        # Task dropdown
        selected_task = st.selectbox(
            "Select an SQL Analysis Task",
            list(queries.keys())
        )

        st.divider()
        st.subheader(selected_task)

        # Execute SQL query
        result = pd.read_sql(
            queries[selected_task],
            conn
        )

        st.success("SQL Query Executed Successfully!")

        # Display SQL output
        st.subheader("SQL Query Output")

        st.dataframe(
            result.head(200),
            use_container_width=True
        )

        if len(result) > 200:
            st.caption(
                f"Showing first 200 rows out of {len(result):,} rows."
            )

        st.divider()
        st.subheader("Data Visualization")

        # TASK 1 - Total Request Volume
        if selected_task.startswith("1."):

            if not result.empty:

                total = int(
                    result.iloc[0]["total_requests"]
                )

                st.metric(
                    label="Total Distinct Requests",
                    value=f"{total:,}"
                )

                st.subheader("Total Request Volume")

                chart_df = pd.DataFrame(
                    {"Request Count": [total]},
                    index=["Total Requests"]
                )

                st.bar_chart(
                    chart_df,
                    use_container_width=True
                )

            else:
                st.warning("No request records found.")

        # TASK 2, 3, 4, 7
        elif (
            selected_task.startswith("2.")
            or selected_task.startswith("3.")
            or selected_task.startswith("4.")
            or selected_task.startswith("7.")
        ):

            if not result.empty:
                st.bar_chart(
                    result.set_index(result.columns[0])[
                        "total_requests"
                    ]
                )

        # TASK 5
        elif selected_task.startswith("5."):

            if not result.empty:
                st.line_chart(
                    result.set_index("request_month")[
                        "total_requests"
                    ]
                )

        # TASK 6
        elif selected_task.startswith("6."):

            if not result.empty:

                weekday_data = (
                    result.groupby(
                        ["weekday_number", "weekday_name"]
                    )["total_requests"]
                    .sum()
                    .reset_index()
                    .sort_values("weekday_number")
                )

                st.write("Requests by Weekday")

                st.bar_chart(
                    weekday_data.set_index("weekday_name")[
                        "total_requests"
                    ]
                )

                hourly_data = (
                    result.groupby("request_hour")[
                        "total_requests"
                    ].sum()
                )

                st.write("Requests by Hour")
                st.bar_chart(hourly_data)

        # TASK 8
        elif selected_task.startswith("8."):

            values = pd.to_numeric(
                result["resolution_hours"],
                errors="coerce"
            ).dropna()

            values = values[values >= 0]

            if not values.empty:

                stats = pd.DataFrame({
                    "Statistic": [
                        "Count",
                        "Mean",
                        "Median",
                        "Minimum",
                        "Maximum",
                        "Standard Deviation"
                    ],
                    "Value": [
                        values.count(),
                        values.mean(),
                        values.median(),
                        values.min(),
                        values.max(),
                        values.std()
                    ]
                })

                st.dataframe(stats, use_container_width=True)

                st.bar_chart(
                    stats.set_index("Statistic")
                )

            else:
                st.warning("No valid resolution records found.")

        # TASK 9
        elif selected_task.startswith("9."):

            if not result.empty:
                st.bar_chart(
                    result.set_index("complaint_type")[
                        "median_resolution_hours"
                    ]
                )

        # TASK 10
        elif selected_task.startswith("10."):

            if not result.empty:
                st.bar_chart(
                    result.set_index("agency")[
                        "median_resolution_hours"
                    ]
                )

        # TASK 11 - IQR OUTLIER ANALYSIS
        elif selected_task.startswith("11."):

            values = pd.to_numeric(
                result["resolution_hours"],
                errors="coerce"
            ).dropna()

            values = values[values >= 0]

            if not values.empty:

                q1 = values.quantile(0.25)
                q3 = values.quantile(0.75)
                iqr = q3 - q1

                lower_limit = q1 - 1.5 * iqr
                upper_limit = q3 + 1.5 * iqr

                outliers = values[
                    (values < lower_limit)
                    | (values > upper_limit)
                ]

                st.metric("Q1", f"{q1:.2f} hours")
                st.metric("Q3", f"{q3:.2f} hours")
                st.metric("IQR", f"{iqr:.2f} hours")
                st.metric("Outlier Count", f"{len(outliers):,}")

                iqr_chart = pd.DataFrame({
                    "Hours": [
                        lower_limit,
                        q1,
                        values.median(),
                        q3,
                        upper_limit
                    ]
                }, index=[
                    "Lower Limit",
                    "Q1",
                    "Median",
                    "Q3",
                    "Upper Limit"
                ])

                st.bar_chart(iqr_chart)

            else:
                st.warning("No valid resolution records found.")

        # TASK 12 - SKEWNESS AND HISTOGRAM
        elif selected_task.startswith("12."):

            values = pd.to_numeric(
                result["resolution_hours"],
                errors="coerce"
            )

            values = values.dropna()
            values = values[values >= 0]

            if not values.empty:

                st.metric(
                    "Median Resolution (hours)",
                    f"{values.median():.2f}"
                )

                st.metric(
                    "Skewness",
                    f"{values.skew():.3f}"
                )

                import numpy as np

                counts, bin_edges = np.histogram(
                    values,
                    bins=20
                )

                labels = [
                    f"{bin_edges[i]:.1f} - {bin_edges[i + 1]:.1f}"
                    for i in range(len(counts))
                ]

                histogram_df = pd.DataFrame(
                    {"Request Count": counts},
                    index=labels
                )

                st.bar_chart(histogram_df)

            else:
                st.warning("No valid resolution records found.")

        # TASK 13 - GEOGRAPHIC MAP
        elif selected_task.startswith("13."):

            if not result.empty:

                map_data = result.rename(
                    columns={
                        "latitude": "lat",
                        "longitude": "lon"
                    }
                )

                map_data["lat"] = pd.to_numeric(
                    map_data["lat"],
                    errors="coerce"
                )

                map_data["lon"] = pd.to_numeric(
                    map_data["lon"],
                    errors="coerce"
                )

                map_data = map_data.dropna(
                    subset=["lat", "lon"]
                )

                if not map_data.empty:
                    st.map(map_data[["lat", "lon"]])
                else:
                    st.warning("No valid coordinates found.")

            else:
                st.warning("No geographic records found.")

        # TASK 14 - CLOSURE RATE
        elif selected_task.startswith("14."):

            if not result.empty:
                st.bar_chart(
                    result.set_index("borough")["closure_rate"]
                )

        # TASK 15 - HIGH VOLUME AND LONG RESOLUTION
        elif selected_task.startswith("15."):

            if not result.empty:
                st.bar_chart(
                    result.set_index("complaint_type")[
                        "median_resolution_hours"
                    ]
                )

        if result.empty:
            st.warning("No records found for this task.")

    except Exception as e:
        st.error(f"Error executing query: {e}")

    finally:
        if conn is not None:
            conn.close()
