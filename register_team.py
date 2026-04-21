import os 
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

supabase =create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])


tournament =supabase.table("tournaments").select("*").execute()
tournament_id = tournament.data[0]["id"]    
print("Tournament ID:", tournament_id)

result = supabase.table("teams").insert({
    "tournament_id": tournament_id,
    "team_name": "Team Alpha",
    "captain_name": "John Doe",
    "contact_email": "john.doe@example.com",
    "region": "North America",
    "status": "pending"
}).execute()

print("Team registered:", result.data)


all_teams = supabase.table("teams").select("*").execute()
print("All teams:", all_teams.data)