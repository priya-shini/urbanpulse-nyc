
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
    st.title("NYC 311 Data")

    try:
        conn = get_connection()

        query = """
            SELECT *
            FROM nyc_311_stage
            LIMIT 200
        """

        df = pd.read_sql(query, conn)

        st.success("MySQL Database Connected Successfully!")
        st.write("Sample NYC 311 Records")
        st.dataframe(df, use_container_width=True)

        conn.close()

    except Exception as e:
        st.error(f"Database connection failed: {e}")
