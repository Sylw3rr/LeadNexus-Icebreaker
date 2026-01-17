import google.generativeai as genai
import os
import toml

# Try to load secrets
try:
    secrets = toml.load('.streamlit/secrets.toml')
    # It might be in a [general] section or top level depending on how user set it up,
    # but initially I didn't put API key in secrets.toml, the app asks for it in UI.
    # Ah, the user Enters it in the UI. 
    # I cannot access the UI input from here easily.
    # I will ask the user to provide it or try to read from env if they set it.
    pass
except:
    pass

print("Please run this script with your API KEY set as an env var or modify the script.")
print("Listing models without key might fail if not authenticated via other means (gcloud).")

# Actually, I'll just make a script that accepts key as input or args, 
# but easier: I will Modify ai_engine.py to print available models if generation fails?
# Or clearer: create a small script that I can run IF I have the key.
# I don't have the key. The user inputs it in the UI.
# So I cannot run this script myself successfully unless I know the key.
# But wait, looking at the error screenshot...
# "AI Generation Error: 404 ... Call ListModels to see..."
# So I should handle this in the APP.

print("This script is a placeholder. I will modify app.py to help debug.")
