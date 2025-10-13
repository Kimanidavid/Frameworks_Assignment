import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(page_title="CORD-19 Data Explorer", layout="wide")
st.title("CORD-19 Data Explorer")
st.write("Simple exploration of COVID-19 research papers (powered by metadata.csv)")

# Load data
@st.cache_data
def load_data():   
    df = pd.read_csv("metadata.csv", low_memory=False)
    return df
data = load_data()

#search bar with tittle suggestions from queried keywords 

search_query = st.text_input("Search", "")
filtered_data = data[
    (data['title'].str.contains(search_query, case=False, na=False)) |
    (data['abstract'].str.contains(search_query, case=False, na=False))
]
returned_titles = filtered_data['title'].dropna().unique().tolist()

if search_query:
    st.write(f"Showing results for '{search_query}':")
    st.write(f"Total Papers Found: {len(filtered_data)}")
    st.dataframe(filtered_data[['title', 'authors', 'journal', 'publish_time', 'url']].head(50))
st.write(f"Total Papers Found: {len(filtered_data)}")
st.dataframe(filtered_data[['title', 'authors', 'journal', 'publish_time', 'url']].head(50))

# Visualization: Top Journals
top_journals = filtered_data['journal'].value_counts().head(10) 
fig, ax = plt.subplots()
top_journals.plot(kind='bar', ax=ax)
ax.set_title("Top 10 Journals")
ax.set_xlabel("Journal")
ax.set_ylabel("Number of Papers")
st.pyplot(fig)

# Top Publishers
top_publishers = filtered_data['authors'].value_counts().head(10)
fig, ax = plt.subplots()
top_publishers.plot(kind='bar', ax=ax)
ax.set_title("Top 10 Publishers")
ax.set_xlabel("Publisher")
ax.set_ylabel("Number of Papers")
st.pyplot(fig)
