import streamlit as st
import pandas as pd
import datetime
import sqlite3
import json
from pathlib import Path

# ----------------- Constants -----------------
DICT_PATH = Path("word_dictionary.json")
DB_PATH = "spelling_words.db"

# ----------------- Initialize Page -----------------
st.set_page_config(
    page_title="Daily 05 Spelling",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- Load Dictionary -----------------
def load_dictionary():
    if DICT_PATH.exists():
        with open(DICT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_dictionary(dictionary):
    with open(DICT_PATH, "w", encoding="utf-8") as f:
        json.dump(dictionary, f, indent=4, ensure_ascii=False)

word_dictionary = load_dictionary()

# ----------------- Dictionary Lookup -----------------
def get_meaning(word, language):
    word = word.lower()
    
    if word in word_dictionary and language in word_dictionary[word]:
        return word_dictionary[word][language]

    return "Meaning not found"

# ----------------- Database Functions -----------------
def init_database():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            english_word TEXT,
            hindi_meaning TEXT,
            gujarati_meaning TEXT
        )
    ''')
    conn.commit()
    conn.close()

def save_words(words):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")
    for word in words:
        if word:
            c.execute(
                "INSERT INTO words (date, english_word, hindi_meaning, gujarati_meaning) VALUES (?, ?, ?, ?)",
                (current_date, word, get_meaning(word, "hindi"), get_meaning(word, "gujarati"))
            )
    conn.commit()
    conn.close()

def get_all_words():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM words ORDER BY date DESC, id DESC", conn)
    conn.close()
    return df

def delete_entries_by_ids(ids):
    if not ids:
        return
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(f"DELETE FROM words WHERE id IN ({','.join('?' for _ in ids)})", ids)
    conn.commit()
    conn.close()

# ----------------- Init DB -----------------
init_database()

# ----------------- CSS Styling -----------------
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.8rem;
        color: #ff7f0e;
        border-bottom: 2px solid #ff7f0e;
        padding-bottom: 0.5rem;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    .word-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin-bottom: 1rem;
    }
    .highlight {
        background-color: #fff4cc;
        padding: 0.5rem;
        border-radius: 5px;
        font-weight: bold;
    }
    .success-msg {
        padding: 1rem;
        background-color: #d4edda;
        color: #155724;
        border-radius: 5px;
        margin: 1rem 0;
    }
    .language-header {
        font-weight: bold;
        color: #2ca02c;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- Title -----------------
st.markdown('<h1 class="main-header">📝 Daily 05 Spelling</h1>', unsafe_allow_html=True)
st.markdown("### Learn English words with Hindi and Gujarati meanings")

# ----------------- Clear inputs -----------------
if st.session_state.get("clear_inputs", False):
    for i in range(1, 6):
        st.session_state[f"word{i}"] = ""
    st.session_state.clear_inputs = False

# ----------------- Input Section -----------------
st.markdown('<div class="sub-header">Enter 05 English Words</div>', unsafe_allow_html=True)
cols = st.columns(5)
word_inputs = [cols[i].text_input(f"Word {i+1}", key=f"word{i+1}", placeholder="Enter word") for i in range(5)]

# ----------------- Save and Show Meanings -----------------
if st.button("Save Words and Show Meanings", type="primary"):
    if all(word_inputs):
        save_words(word_inputs)
        st.markdown('<div class="success-msg">Words saved successfully! Here are the meanings:</div>', unsafe_allow_html=True)

        for i, word in enumerate(word_inputs, 1):
            hindi_meaning = get_meaning(word, "hindi")
            gujarati_meaning = get_meaning(word, "gujarati")
            st.markdown(f'''
            <div class="word-card">
                <h3>Word {i}: <span class="highlight">{word}</span></h3>
                <p><span class="language-header">Hindi:</span> {hindi_meaning}</p>
                <p><span class="language-header">Gujarati:</span> {gujarati_meaning}</p>
            </div>
            ''', unsafe_allow_html=True)

        st.session_state.clear_inputs = True
        st.experimental_rerun()
    else:
        st.error("Please enter all 5 words.")

# ----------------- Word Database with Delete Option -----------------
st.markdown('<div class="sub-header">Word Database (Select & Delete)</div>', unsafe_allow_html=True)
df = get_all_words()

if not df.empty:
    selected_ids = []
    with st.form("delete_form"):
        for idx, row in df.iterrows():
            selected = st.checkbox(
                f"{row['date']} - {row['english_word']} (Hindi: {row['hindi_meaning']}, Gujarati: {row['gujarati_meaning']})",
                key=f"row_{row['id']}"
            )
            if selected:
                selected_ids.append(str(row["id"]))

        st.form_submit_button("Delete Selected Entries", on_click=lambda: delete_entries_by_ids(selected_ids))
        if selected_ids:
            st.warning(f"{len(selected_ids)} entries selected for deletion. Click 'Delete Selected Entries' to confirm.")

    # Show table below checkboxes
    st.dataframe(df[['date', 'english_word', 'hindi_meaning', 'gujarati_meaning']], use_container_width=True)

    # Download option
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button("Download Database as CSV", csv, "daily_words_database.csv", "text/csv")

    # Metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Words", len(df))
    with col2:
        st.metric("Unique Dates", df['date'].nunique())
    with col3:
        st.metric("Last Updated", df['date'].iloc[0])
else:
    st.info("No words in the database yet. Enter words above to get started.")

# ----------------- Sidebar: Dictionary Editor -----------------
with st.sidebar:
    st.markdown("## Instructions")
    st.markdown("""
    1. Enter 5 English words  
    2. Click the button to save and view meanings  
    3. Words are saved in the database  
    4. Use checkboxes to delete entries  
    5. You can download the database as CSV  
    """)

    st.markdown("## Update Dictionary")
    with st.form("add_to_dictionary"):
        new_word = st.text_input("English Word").strip().lower()
        new_hindi = st.text_input("Hindi Meaning").strip()
        new_gujarati = st.text_input("Gujarati Meaning").strip()
        submitted = st.form_submit_button("Add / Update Word")

        if submitted:
            if new_word and new_hindi and new_gujarati:
                word_dictionary[new_word] = {
                    "hindi": new_hindi,
                    "gujarati": new_gujarati
                }
                save_dictionary(word_dictionary)
                st.success(f"✅ '{new_word}' added.")
