import os
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Sahulat Data Dashboard", layout="wide")

st.title("Sahulat Data Cleaning Dashboard")
st.caption("Overview of cleaned bookings, customers, and payments data")


def resolve_data_dir():
  """Locate the folder containing cleaned CSVs and charts."""
  candidates = [
      "clean_output",
      ".",
      os.path.join("..", "clean_output"),
  ]
  for path in candidates:
    if os.path.exists(
        os.path.join(path, "cleaning_summary_report.csv")
    ) or os.path.exists(os.path.join(path, "bookings_clean.csv")):
      return path
  return "clean_output" if os.path.isdir("clean_output") else "."


DATA_DIR = resolve_data_dir()
SUMMARY_FILE = os.path.join(DATA_DIR, "cleaning_summary_report.csv")
CHARTS_DIR = os.path.join(DATA_DIR, "charts")


def safe_read_csv(path):
  try:
    if os.path.exists(path):
      return pd.read_csv(path), None
    return None, f"File not found: {path}"
  except Exception as exc:
    return None, f"Error reading {path}: {exc}"


# Sidebar Filters
st.sidebar.header("Filters")
st.sidebar.caption(f"Folder: {os.path.abspath(DATA_DIR)}")

dataset_options = {
    "Bookings": "bookings_clean.csv",
    "Customers": "customers_clean.csv",
    "Payments": "payments_clean.csv",
}
selected_label = st.sidebar.selectbox(
    "Dataset", list(dataset_options.keys())
)
search_term = st.sidebar.text_input("Search keyword", "").strip()
only_missing = st.sidebar.checkbox("Only rows with missing values", value=False)
row_limit = st.sidebar.slider(
    "Preview rows", min_value=10, max_value=200, value=30, step=10
)

# Load selected dataset
csv_path = os.path.join(DATA_DIR, dataset_options[selected_label])
df_clean, df_err = safe_read_csv(csv_path)

# Apply sidebar filters
filtered_df = None
if df_clean is not None:
  filtered_df = df_clean.copy()
  if only_missing:
    filtered_df = filtered_df[filtered_df.isna().any(axis=1)]
  if search_term:
    mask = filtered_df.apply(
        lambda row: row.astype(str)
        .str.contains(search_term, case=False, na=False)
        .any(),
        axis=1,
    )
    filtered_df = filtered_df[mask]

# Summary Report
st.subheader("Cleaning Summary Report")
summary_df, summary_err = safe_read_csv(SUMMARY_FILE)
if summary_df is not None:
  st.dataframe(summary_df, use_container_width=True)
else:
  st.info(summary_err)

st.divider()

# Filtered Dataset Preview
st.subheader(f"{selected_label} Data Preview")
if filtered_df is not None:
  m1, m2, m3 = st.columns(3)
  m1.metric("Filtered Rows", len(filtered_df))
  m2.metric("Columns", len(filtered_df.columns))
  m3.metric("Missing Cells", int(filtered_df.isna().sum().sum()))
  st.dataframe(filtered_df.head(row_limit), use_container_width=True)
else:
  st.warning(df_err)

st.divider()

# 4 Charts Grid (2x2)
st.subheader("Charts")


def render_chart_1_missingness(df, title):
  st.markdown(f"**1. {title}**")
  if df is None or df.empty:
    st.info("No data available for missingness chart.")
    return
  null_counts = df.isna().sum()
  null_counts = null_counts[null_counts > 0]
  if not null_counts.empty:
    st.bar_chart(null_counts)
  else:
    st.bar_chart(pd.Series({"Missing Values": 0}))


def render_chart_2_numeric_dist(df, title):
  st.markdown(f"**2. {title}**")
  if df is None or df.empty:
    st.info("No data available for numeric chart.")
    return
  num_cols = df.select_dtypes(include="number").columns.tolist()
  if num_cols:
    col_choice = st.selectbox(
        "Numeric column", num_cols, key="num_col_chart_2"
    )
    st.line_chart(df[col_choice].dropna().head(100))
  else:
    st.info("No numeric columns found in this dataset.")


def render_chart_3_category_counts(df, title):
  st.markdown(f"**3. {title}**")
  if df is None or df.empty:
    st.info("No data available for category chart.")
    return
  cat_cols = df.select_dtypes(exclude="number").columns.tolist()
  if cat_cols:
    cat_choice = st.selectbox(
        "Category column", cat_cols, key="cat_col_chart_3"
    )
    top_vals = (
        df[cat_choice].fillna("Missing").astype(str).value_counts().head(10)
    )
    st.bar_chart(top_vals)
  else:
    st.info("No categorical columns found in this dataset.")


def render_chart_4_summary_or_png(summary_data, charts_folder, title):
  st.markdown(f"**4. {title}**")
  if summary_data is not None and not summary_data.empty:
    num_summary = summary_data.select_dtypes(include="number")
    if not num_summary.empty:
      label_col = summary_data.columns[0]
      chart_df = num_summary.copy()
      chart_df.index = summary_data[label_col].astype(str)
      st.bar_chart(chart_df)
      return
  if os.path.isdir(charts_folder):
    pngs = sorted([f for f in os.listdir(charts_folder) if f.endswith(".png")])
    if pngs:
      st.image(
          os.path.join(charts_folder, pngs[0]),
          caption=pngs[0],
          use_container_width=True,
      )
      return
  st.info("No summary numbers or PNG chart found for Chart 4.")


row1_col1, row1_col2 = st.columns(2)
with row1_col1:
  render_chart_1_missingness(filtered_df, "Missing Values by Column")
with row1_col2:
  render_chart_2_numeric_dist(filtered_df, "Numeric Trend (First 100 Rows)")

row2_col1, row2_col2 = st.columns(2)
with row2_col1:
  render_chart_3_category_counts(filtered_df, "Top 10 Categories")
with row2_col2:
  render_chart_4_summary_or_png(
      summary_df, CHARTS_DIR, "Cleaning Summary / Chart"
  )
