import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

# get all tournaments
print("=== TOURNAMENTS ===")
tournaments = supabase.table("tournaments").select("*").execute()
for t in tournaments.data:
    print(f"Name: {t['name']} | Game: {t['game']} | Status: {t['status']}")

# get all teams
print("\n=== TEAMS ===")
teams = supabase.table("teams").select("*").execute()
for t in teams.data:
    print(f"Team: {t['team_name']} | Captain: {t['captain_name']} | Status: {t['status']}")