import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="CORD-19 Data Explorer", layout="wide")
st.title("CORD-19 Data Explorer")
st.write("Simple exploration of COVID-19 research papers (powered by metadata.csv)")

@st.cache_data
def load_metadata(path="metadata.csv"):
    try:
        df = pd.read_csv(path, low_memory=False)
    except FileNotFoundError:
        return None

    # Normalize column names
    df.columns = [c.strip() for c in df.columns]

    # Detect title, date, authors, source/journal columns
    cols_lower = {c.lower(): c for c in df.columns}

    title_col = next((cols_lower[c] for c in cols_lower if "title" in c), None)
    author_col = next((cols_lower[c] for c in cols_lower if "author" in c), None)
    date_col = next((cols_lower[c] for c in cols_lower if ("publish" in c or "date" in c or "time" in c)), None)
    journal_col = next((cols_lower[c] for c in cols_lower if "journal" in c), None)
    source_col = next((cols_lower[c] for c in cols_lower if "source" in c or "source_x" in c), None)

    # Parse dates
    if date_col:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df["year"] = df[date_col].dt.year
    else:
        df["year"] = pd.NA

    # Create safe columns to use in UI
    df["_title"] = df[title_col] if title_col in df.columns else df.iloc[:, 0].astype(str)
    df["_authors"] = df[author_col] if author_col in df.columns else ""
    df["_journal"] = df[journal_col] if journal_col in df.columns else ""
    df["_source"] = df[source_col] if source_col in df.columns else ""
    df["_date"] = df[date_col] if date_col in df.columns else pd.NaT

    return df

data = load_metadata("metadata.csv")
if data is None:
    st.error("metadata.csv not found in the app directory. Please add metadata.csv and reload.")
    st.stop()

# Sidebar filters
st.sidebar.header("Filters")
years = data["year"].dropna().astype(int)
if not years.empty:
    min_year, max_year = int(years.min()), int(years.max())
else:
    min_year, max_year = 2019, 2022

year_range = st.sidebar.slider("Select year range", min_year, max_year, (max(min_year, 2019), max_year))
sources = sorted(data["_source"].dropna().astype(str).unique())
selected_sources = st.sidebar.multiselect("Source (preprint / repository)", sources, default=sources[:5])

journals = sorted(data["_journal"].dropna().astype(str).unique())
selected_journals = st.sidebar.multiselect("Journal", journals, default=journals[:5])

# Apply filters
filtered = data.copy()
if "year" in filtered.columns:
    filtered = filtered[(filtered["year"].notna()) & (filtered["year"].astype(int) >= year_range[0]) & (filtered["year"].astype(int) <= year_range[1])]
if selected_sources:
    filtered = filtered[filtered["_source"].astype(str).isin(selected_sources)]
if selected_journals:
    filtered = filtered[filtered["_journal"].astype(str).isin(selected_journals)]

st.write(f"Showing {len(filtered)} papers (filtered) — Year range: {year_range[0]}–{year_range[1]}")

# Show dataframe head and summary stats
with st.expander("Preview filtered data (first 10 rows)"):
    st.dataframe(filtered[["_title", "_authors", "_journal", "_source", "_date", "year"]].head(10))

# Visualization: papers per year
counts = filtered["year"].dropna().astype(int).value_counts().sort_index()
if not counts.empty:
    fig, ax = plt.subplots()
    counts.plot(kind="bar", ax=ax)
    ax.set_xlabel("Year")
    ax.set_ylabel("Number of papers")
    ax.set_title("Papers per year (filtered)")
    st.pyplot(fig)
else:
    st.info("No year data available for the current filters to build a chart.")

# Top journals table
top_journals = filtered["_journal"].fillna("Unknown").value_counts().head(10)
st.write("Top journals / sources (filtered):")
st.table(top_journals)

# Search by title with suggestions using actual metadata
st.write("Search article titles:")
search_query = st.text_input("Type to search titles", "")
titles = filtered["_title"].astype(str).dropna().unique()
suggestions = []
if search_query:
    suggestions = [t for t in titles if search_query.lower() in t.lower()]
    if suggestions:
        st.write("Suggestions:")
        for s in suggestions[:10]:
            st.write(f"- {s}")
    else:
        st.write("No matches found.")

# Allow selecting one article to view metadata
selected_title = st.selectbox("Or select an article to view details", options=[""] + list(titles))
if selected_title:
    row = filtered[filtered["_title"] == selected_title].iloc[0]
    st.subheader(row["_title"])
    st.write("Authors:", row["_authors"])
    st.write("Source:", row["_source"])
    st.write("Journal:", row["_journal"])
    st.write("Publish time:", row["_date"])
    # display other available fields (first 10 non-empty)
    other_cols = [c for c in filtered.columns if c not in ["_title", "_authors", "_journal", "_source", "_date", "year"]]
    details = {c: row[c] for c in other_cols if pd.notna(row[c]) and str(row[c]).strip() != ""}
    if details:
        st.write("Additional metadata:")
        st.json({k: (str(v)[:100] + "..." if len(str(v)) > 100 else str(v)) for k, v in details.items()})
    else:
        st.write("No additional metadata available for this article.")

# Option to download filtered subset
if not filtered.empty:
    csv = filtered.to_csv(index=False)
    st.download_button("Download filtered metadata as CSV", csv, file_name="filtered_metadata.csv", mime="text/csv")

st.write("Visualizations and features are driven directly from metadata.csv.")
