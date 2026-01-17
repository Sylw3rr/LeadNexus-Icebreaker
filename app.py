import streamlit as st
import pandas as pd
import time
from utils.scraper import scrape_website
from utils.ai_engine import generate_icebreaker
from utils.db import init_db, add_client, get_clients, save_result, get_history, delete_history
import os

# --- Page Config ---
st.set_page_config(
    page_title="LeadNexus Icebreaker Tool",
    page_icon="❄️",
    layout="wide" # Changed to wide for better table viewing
)

# --- Init DB ---
init_db()

# --- CSS Styling ---
st.markdown("""
<style>
    .stButton>button {
        width: 100%;
        background-color: #FF4B4B;
        color: white;
    }
    .status-box {
        padding: 10px;
        border-radius: 5px;
        background-color: #262730;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

# --- Authentication ---
def check_login():
    """Returns `True` if the user had the correct username and password."""
    
    # Hardcoded credentials as requested
    VALID_USERS = {
        "Debil#1": "Le@dNexus@gmail",
        "Debil#2": "Le@dNexus@gmail"
    }

    def login_entered():
        """Checks whether a password entered by the user is correct."""
        user = st.session_state.get("username", "")
        pwd = st.session_state.get("password", "")
        
        if user in VALID_USERS and VALID_USERS[user] == pwd:
            st.session_state["password_correct"] = True
            # Clean up inputs
            del st.session_state["password"]
            del st.session_state["username"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        # First run, show inputs
        st.text_input("Użytkownik", key="username")
        st.text_input("Hasło", type="password", key="password", on_change=login_entered)
        return False
    elif not st.session_state["password_correct"]:
        # Failed
        st.text_input("Użytkownik", key="username")
        st.text_input("Hasło", type="password", key="password", on_change=login_entered)
        st.error("😕 Login lub hasło nieprawidłowe")
        return False
    else:
        # Correct
        return True

if check_login():
    # --- Main App Interface ---
    st.title("❄️ LeadNexus Icebreaker Generator")
    
    # Sidebar for Settings
    with st.sidebar:
        st.header("⚙️ Ustawienia")
        
        # Try to get key from secrets
        if "GEMINI_API_KEY" in st.secrets:
            api_key = st.secrets["GEMINI_API_KEY"]
            st.success("✅ API Key załadowany z sekretów")
        else:
            api_key = st.text_input("Gemini API Key", type="password", help="Wklej swój klucz API Google Gemini")
            if not api_key:
                st.warning("⚠️ Podaj klucz API, aby kontynuować.")
        
        st.divider()
        st.subheader("📁 Zarządzanie Klientami")
        
        # Client Selection
        clients = get_clients()
        client_names = [c["name"] for c in clients]
        selected_client_name = st.selectbox("Wybierz Projekt / Klienta:", ["+ Dodaj Nowego"] + client_names)
        
        current_client_id = None
        
        if selected_client_name == "+ Dodaj Nowego":
            new_client_name = st.text_input("Nazwa nowego klienta:")
            if st.button("Utwórz Klienta"):
                if new_client_name:
                    add_client(new_client_name)
                    st.success(f"Dodano: {new_client_name}")
                    st.rerun()
        else:
            # Find ID
            for c in clients:
                if c["name"] == selected_client_name:
                    current_client_id = c["id"]
                    break

    if not current_client_id:
        st.info("👈 Wybierz lub stwórz klienta w pasku bocznym, aby rozpocząć.")
    else:
        # Tabs for Generator and History
        tab_gen, tab_hist = st.tabs(["🚀 Generator", "📜 Historia"])

        with tab_gen:
            st.markdown(f"### Projekt: **{selected_client_name}**")
            st.markdown("Generuj spersonalizowane otwieracze.")
            
            # Input Section
            col1, col2 = st.columns([2, 1])
            
            with col1:
                input_method = st.radio("Wybierz metodę:", ["Lista URL", "Plik CSV"])
            
            with col2:
                language = st.selectbox("Język Icebreakera:", ["Polski", "English", "Auto (Detect)"])
            
            urls_to_process = []

            if input_method == "Lista URL":
                raw_urls = st.text_area("Wklej linki (jeden pod drugim):", height=150, placeholder="fireart.studio\noakfusion.com")
                if raw_urls:
                    urls_to_process = [url.strip() for url in raw_urls.split('\n') if url.strip()]

            elif input_method == "Plik CSV":
                uploaded_file = st.file_uploader("Wgraj plik .csv", type=["csv"])
                if uploaded_file is not None:
                    df = pd.read_csv(uploaded_file)
                    # Try to find a URL column
                    possible_cols = [col for col in df.columns if 'url' in col.lower() or 'website' in col.lower() or 'strona' in col.lower()]
                    if possible_cols:
                        target_col = st.selectbox("Wybierz kolumnę z URL:", possible_cols)
                        urls_to_process = df[target_col].dropna().tolist()
                    else:
                        st.error("Nie znaleziono kolumny z 'url' lub 'website'.")

            # Action Section
            if urls_to_process:
                st.info(f"Znaleziono {len(urls_to_process)} stron do analizy. Język: {language}")
                
                if st.button("🚀 URUCHOM MASZYNĘ"):
                    if not api_key:
                        st.error("❌ Brakuje klucza API Gemini!")
                    else:
                        # Processing
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        results = []

                        for i, url in enumerate(urls_to_process):
                            status_text.text(f"Analizuję {i+1}/{len(urls_to_process)}: {url}...")
                            
                            # 1. Scrape
                            content = scrape_website(url)
                            
                            # 2. AI Generate
                            icebreaker = generate_icebreaker(content, url, api_key, language)
                            
                            # 3. Save to DB
                            save_result(current_client_id, url, icebreaker)

                            results.append({
                                "URL": url,
                                "Icebreaker": icebreaker
                            })

                            # Critical Stop
                            if icebreaker.startswith("AI Error") or "Quota exceeded" in icebreaker:
                                st.error(f"⛔ Zatrzymano awaryjnie przy {url}. Powód: Limit API lub błąd krytyczny.")
                                st.warning("Wyniki częściowe zostały zachowane.")
                                break

                            # Update progress
                            progress_bar.progress((i + 1) / len(urls_to_process))
                            time.sleep(1) # Faster processing (1s)

                        status_text.text("✅ Gotowe!")
                        st.success("Wszystkie strony przetworzone i zapisane w bazie!")

                        # Results Section (Current Run)
                        st.subheader("Wyniki (Ta sesja)")
                        results_df = pd.DataFrame(results)
                        st.data_editor(results_df, num_rows="dynamic")

        with tab_hist:
            st.markdown(f"### Historia: {selected_client_name}")
            history_df = get_history(current_client_id)
            
            if not history_df.empty:
                # --- Status Emoji Logic ---
                def get_status(text):
                    text = str(text).lower()
                    if "system_msg" in text:
                        return "🛡️" # System Fallback (Scraper blocked)
                    if "imponuje mi" in text or "profesjonalne portfolio" in text or "wasza strona" in text:
                        return "⚠️" # Generic/Bronze
                    if "robi robotę" in text or "szacun" in text or "zaciekawił" in text:
                        return "✅" # Specific/Gold/Silver (likely)
                    return "✅" # Default to ok if unsure

                # Add Status Column at the beginning
                history_df.insert(0, "Status", history_df["icebreaker"].apply(get_status))

                # Search Filter
                search_query = st.text_input("🔍 Szukaj w historii (URL lub Tekst):", "")
                
                if search_query:
                    # Filter matching rows
                    mask = history_df.astype(str).apply(lambda x: x.str.contains(search_query, case=False, na=False)).any(axis=1)
                    history_df = history_df[mask]
                
                # Display
                st.dataframe(history_df, use_container_width=True)
                
                col_actions1, col_actions2 = st.columns([1, 1])
                
                with col_actions1:
                    # Export with BOM (utf-8-sig) for Excel
                    csv = history_df.to_csv(index=False).encode('utf-8-sig')
                    st.download_button(
                        label="📥 Pobierz CSV",
                        data=csv,
                        file_name=f'icebreakers_{selected_client_name}.csv',
                        mime='text/csv',
                    )
                
                with col_actions2:
                   # Clear History
                   if st.button("🗑️ Wyczyść Historię"):
                       delete_history(current_client_id)
                       st.success("Historia wyczyszczona.")
                       st.rerun()

            else:
                st.info("Brak historii dla tego klienta.")
