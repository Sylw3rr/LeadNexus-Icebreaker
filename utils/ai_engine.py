import google.generativeai as genai
import os
import time

def get_available_models(api_key):
    try:
        genai.configure(api_key=api_key)
        return [m.name for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
    except:
        return []

def generate_icebreaker(text: str, domain: str, api_key: str, language: str = "Auto (Detect)") -> str:
    """
    Generates a personalized BUSINESS HOOK using Gemini AI.
    Focus: Observation + Business Relevance (No compliments).
    """
    
    # 0. Setup Fallback strings (Business Neutral, NOT Compliments)
    # Zmieniamy "jesteście super" na "czy szukacie projektów"
    FALLBACK_SAFE_PL = f"Przeglądając {domain} zauważyłem Wasz profil działalności – czy celujecie teraz w skalowanie sprzedaży w tym konkretnym sektorze?"
    FALLBACK_SAFE_EN = f"Reviewing {domain}, I noticed your specific market focus – are you currently looking to scale your B2B operations in this sector?"
    
    # default fallback
    default_fallback = FALLBACK_SAFE_PL if ".pl" in domain else FALLBACK_SAFE_EN

    # 1. Check for Scraper Failures
    is_weak_input = False
    if not text or len(text) < 50 or "SYSTEM_MSG" in text or "ERROR" in text:
        is_weak_input = True
        # W przypadku braku treści, nie prosimy o komplement, tylko o neutralne pytanie biznesowe
        text = f"DOMAIN_NAME: {domain}. Content unavailable. Generate a generic business question about scaling capacity."

    try:
        genai.configure(api_key=api_key)
        
        # User limits workaround: Try all Lite/Flash models
        models_to_try = [
            'models/gemini-2.0-flash-lite-preview-02-05',
            'models/gemini-2.0-flash',
            'models/gemini-1.5-flash',
            'models/gemini-flash-latest'
        ]

        # Determine language instruction
        lang_instruction = ""
        if language == "Polski":
            lang_instruction = "Target Language: Polish (Polski). Output ONLY Polish."
        elif language == "English":
            lang_instruction = "Target Language: English. Output ONLY English."
        else:
            lang_instruction = "Detect language from content. If .pl or Polish content -> Polish. Else -> English."

        # --- NOWY PROMPT (MECHANIK STYLE) ---
        prompt = f"""
        Jesteś Analitykiem Biznesowym / CTO. Twoim celem jest rozpoczęcie rozmowy B2B z Software Housem lub Agencją.
        
        ZADANIE:
        Napisz 1 zdanie (Icebreaker), które łączy ZNALEZIONY FAKT ze strony z PYTANIEM O MOŻLIWOŚCI WSPÓŁPRACY (Bench/Capacity).

        ZASADY KRYTYCZNE (Business Protocol):
        1. 🚫 ZAKAZ SŁÓW: "imponuje", "fajne", "super", "niesamowite", "gratuluję", "profesjonalne". To brzmi sztucznie.
        2. 🎯 STRUKTURA: [Fakt/Obserwacja] + [Pytanie/Mostek biznesowy].
        3. 📉 DŁUGOŚĆ: Max 25 słów. Krótko i na temat.

        HIERARCHIA DANYCH:
        1. 🥇 Case Study / Klient: "Widzę, że wdrażaliście [Technologia] dla [Klient]..."
        2. 🥈 Technologia / Stack: "Zauważyłem, że specjalizujecie się w [Technologia]..."
        3. 🥉 (Fallback) Specjalizacja: "Widzę, że skupiacie się na branży [Branża]..."

        PRZYKŁADY (DOBRZE):
        - "Widzę, że robiliście projekt dla Banku X w Javie – czy szukacie podobnych zleceń w Fintechu?"
        - "Analizując Wasze portfolio w automotive, zastanawiam się, czy macie wolne moce przerobowe w tym stacku?"
        - "Zauważyłem Wasz nacisk na React Native – czy ten tech-stack jest teraz Waszym priorytetem sprzedażowym?"

        PRZYKŁADY (ŹLE - TEGO NIE RÓB):
        - "Macie super stronę!" (Banalne)
        - "Imponuje mi Wasze doświadczenie." (Wazelina)
        - "Jesteście liderem rynku." (Fałsz)

        CONTEXT: {lang_instruction}
        
        DANE DO ANALIZY:
        Domena: {domain}
        Treść ze strony: {text[:8000]}
        """

        errors = []
        
        for model_name in models_to_try:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(prompt)
                result = response.text.strip()
                
                # --- POST-PROCESSING ---
                result = result.replace('"', '').replace("'", "")
                if ":" in result:
                    result = result.split(":")[-1].strip()

                # SAFETY CHECK
                bad_signals = ["model", "nie znalazłem", "error", "sorry", "brak treści", "openai", "language model"]
                if any(x in result.lower() for x in bad_signals) or len(result) < 10:
                    return default_fallback

                return result

            except Exception as e:
                # Error handling stays the same...
                if "429" in str(e) or "Quota" in str(e):
                     continue
                continue

        return default_fallback

    except Exception:
        return default_fallback
