import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

result = supabase.table("tournaments").insert({
    "name": "Arenax Season 1",
    "game": "Dota 2",
    "format": "online",
    "status": "upcoming"
}).execute()

print("Tournament created:", result.data)

all_tournaments = supabase.table("tournaments").select("*").execute()
print("All tournaments:", all_tournaments.data)