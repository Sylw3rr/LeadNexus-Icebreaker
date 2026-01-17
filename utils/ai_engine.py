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
    Generates a personalized icebreaker using Gemini AI.
    Ensures a result is ALWAYS returned, never an error.
    """
    
    # 0. Setup Fallback strings
    # If all else fails, this is the "Nuclear Option" safe text
    FALLBACK_SAFE_PL = f"Zaciekawiła mnie Wasza strona {domain}, wygląda na to, że robicie kawał dobrej roboty w swojej branży."
    FALLBACK_SAFE_EN = f"I came across {domain} and was impressed by your professional presence in the industry."
    
    # default fallback based on simple heuristic if we don't know lang yet
    default_fallback = FALLBACK_SAFE_PL if ".pl" in domain else FALLBACK_SAFE_EN

    # 1. Check for Scraper Failures (Soft Fail)
    # If the scraper said "SYSTEM_MSG" or failed, we skip the deep analysis and ask AI for a polite generic intro based on domain.
    # We still ask AI because it might infer something from the domain name itself.
    is_weak_input = False
    if not text or len(text) < 50 or "SYSTEM_MSG" in text or "ERROR" in text:
        is_weak_input = True
        text = f"DOMAIN_NAME: {domain}. (Content unavailable). Please generate a generic polite business intro."

    try:
        genai.configure(api_key=api_key)
        
        # User limits workaround: Try all Lite/Flash models
        models_to_try = [
            'models/gemini-2.0-flash-lite-preview-02-05',
            'models/gemini-2.0-flash-lite-preview',
            'models/gemini-2.0-flash-lite',
            'models/gemini-flash-lite-latest',
            'models/gemini-2.5-flash-lite',
            'models/gemini-2.0-flash-exp',
            'models/gemini-flash-latest', 
            'models/gemini-2.0-flash',
            'models/gemini-2.5-flash',
        ]

        # Determine language instruction
        lang_instruction = ""
        if language == "Polski":
            lang_instruction = "Target Language: Polish (Polski). Output ONLY Polish."
        elif language == "English":
            lang_instruction = "Target Language: English. Output ONLY English."
        else:
            lang_instruction = "Detect language from content/domain. If .pl or Polish content -> Polish. Else -> English."

        # PROMPT CONSTRUCTION
        prompt = f"""
        Jesteś doświadczonym sprzedawcą B2B. Piszesz ultra-krótkie, luźne zdanie otwierające (icebreaker), które pokazuje, że sprawdziłeś firmę.

        CEL:
        Napisz 1 zdanie (max 20 słów), które chwali firmę za coś konkretnego.

        HIERARCHIA (Co szukać):
        1. 🥇 ZŁOTO: Konkretny Klient / Case Study / Technologia (np. "zrobiliście appkę dla X", "używacie Reacta").
        2. 🥈 SREBRO: Konkretna usługa / Wartość (np. "macie świetnie rozpisany proces migracji chmurowej").
        3. 🥉 BRĄZ (Awaryjnie): Ogólny, ale miły komplement (np. "imponuje mi Wasze doświadczenie w [branża z domeny]", "macie bardzo profesjonalne portfolio").

        ZASADY KRYTYCZNE:
        - 🛑 ŻADNYCH BŁĘDÓW. Nigdy nie pisz "nie znalazłem", "słaby content", "error".
        - 🛑 Jeśli nie ma treści -> ZMYŚL miły, bezpieczny ogólnik o profesjonalizmie.
        - 🛑 Bez "Hej", "Cześć" (sam icebreaker).
        - 🛑 Bez pytań na końcu.
        - Styl: Luźny, biznesowy, "kumpel z branży".

        CONTEXT: {lang_instruction}
        
        DANE (Może być puste/błąd - wtedy użyj domeny):
        Domena: {domain}
        Treść: {text[:10000]}
        """

        errors = []
        
        # Try models in sequence
        for model_name in models_to_try:
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(prompt)
                result = response.text.strip()
                
                # --- POST-PROCESSING ---
                # 1. Clean quotes
                result = result.replace('"', '').replace("'", "")
                
                # 2. Clean prefixes
                if ":" in result:
                    result = result.split(":")[-1].strip()

                # 3. SAFETY CHECK: Did AI complain?
                bad_signals = ["model", "nie znalazłem", "słaby content", "cannot", "sorry", "przepraszam", "error", "brak treści"]
                if any(x in result.lower() for x in bad_signals) or len(result) < 5:
                    # AI failed to be creative -> Use manual fallback
                    return default_fallback

                return result

            except Exception as e:
                if "429" in str(e) or "Quota exceeded" in str(e) or "404" in str(e) or "not found" in str(e):
                     continue # Try next model
                else:
                     errors.append(f"{model_name}: {str(e)}")
                     continue

        # If all models failed
        return default_fallback

    except Exception:
        return default_fallback
