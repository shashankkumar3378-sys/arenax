from http import client
import os
import smtplib
from dotenv import load_dotenv
from supabase import create_client
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException


load_dotenv()


supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

# ── TOOL 1 ───────────────────────────────────────────
def get_all_tournaments():
    """Get all tournaments from the database."""
    result = supabase.table("tournaments").select("*").execute()
    if not result.data:
        return "No tournaments found."
    output = "Current tournaments:\n"
    for t in result.data:
        output += f"- {t['name']} | Game: {t['game']} | Format: {t['format']} | Status: {t['status']}\n"
    return output

# ── TOOL 2 ───────────────────────────────────────────
def register_team(team_name: str, captain_name: str,
                  contact_email: str, region: str, game: str):
    """Register a new team into a tournament."""

    # find tournament
    tournament = supabase.table("tournaments")\
        .select("*")\
        .eq("game", game)\
        .execute()

    if not tournament.data:
        return f"No tournament found for {game}."

    tournament_id = tournament.data[0]["id"]

    # check if team name already registered
    existing_team = supabase.table("teams")\
        .select("*")\
        .eq("team_name", team_name)\
        .eq("tournament_id", tournament_id)\
        .execute()

    if existing_team.data:
        return f"Team '{team_name}' is already registered for {game}. Please use a different team name."

    # check if email already registered
    existing_email = supabase.table("teams")\
        .select("*")\
        .eq("contact_email", contact_email)\
        .eq("tournament_id", tournament_id)\
        .execute()

    if existing_email.data:
        return f"Email '{contact_email}' is already registered for {game}. Each team needs a unique email."

    # register the team
    result = supabase.table("teams").insert({
        "tournament_id": tournament_id,
        "team_name":     team_name,
        "captain_name":  captain_name,
        "contact_email": contact_email,
        "region":        region,
        "status":        "pending"
    }).execute()

    send_confirmation_email(team_name, captain_name, contact_email, game)

    return f"Team '{team_name}' registered successfully! Confirmation email sent to {contact_email}. Status: pending approval."

# ── TOOL 3 ───────────────────────────────────────────
def get_all_teams(game: str = None):
    """Get all registered teams, optionally filter by game."""
    if game:
        tournament = supabase.table("tournaments")\
            .select("*")\
            .eq("game", game)\
            .execute()
        if not tournament.data:
            return f"No tournament found for {game}."
        tournament_id = tournament.data[0]["id"]
        result = supabase.table("teams")\
            .select("*")\
            .eq("tournament_id", tournament_id)\
            .execute()
    else:
        result = supabase.table("teams").select("*").execute()
    if not result.data:
        return "No teams registered yet."
    output = "Registered teams:\n"
    for t in result.data:
        output += f"- {t['team_name']} | Captain: {t['captain_name']} | Region: {t['region']} | Status: {t['status']}\n"
    return output

# ── TOOL 4 ───────────────────────────────────────────
def check_registration_status(team_name: str):
    """Check the registration status of a team."""
    result = supabase.table("teams")\
        .select("*")\
        .ilike("team_name", f"%{team_name}%")\
        .execute()
    if not result.data:
        return f"No team found with name '{team_name}'."
    team = result.data[0]
    if team["status"] == "pending":
        message = "Your registration is pending approval."
    elif team["status"] == "approved":
        message = "Your registration is approved! Get ready to play."
    elif team["status"] == "rejected":
        message = "Your registration was rejected. Contact admin@arenax.gg"
    return (
        f"Team: {team['team_name']}\n"
        f"Captain: {team['captain_name']}\n"
        f"Region: {team['region']}\n"
        f"Status: {team['status'].upper()}\n"
        f"{message}"
    )

# ── TOOL 5 ───────────────────────────────────────────
def get_prize_info(game: str = None):
    """Get prize money for a specific game or all games."""
    if game:
        result = supabase.table("prizes")\
            .select("*")\
            .eq("game", game)\
            .execute()
        if not result.data:
            return f"No prize info found for {game}."
        output = f"Prizes for {game}:\n"
        for p in result.data:
            output += f"  {p['placement']} place: {p['currency']} {p['prize_amount']}\n"
        return output
    else:
        result = supabase.table("prizes")\
            .select("*")\
            .eq("placement", "1st")\
            .execute()
        if not result.data:
            return "No prize info found."
        output = "1st place prizes per game:\n"
        for p in result.data:
            output += f"  {p['game']}: {p['currency']} {p['prize_amount']}\n"
        return output


# ── TOOL 6 ───────────────────────────────────────────
def get_schedule(game: str= None , team_name : str = None):
    """Get tournament schedule for a specific game or team."""
    if team_name:
        result = supabase.table("schedule")\
            .select("*")\
            .or_(f"team1.ilike.%{team_name}%,team2.ilike.%{team_name}%")\
            .execute()         
        if not result.data:
            return f"No schedule found for team '{team_name}'."
        output = f"Schedule for team '{team_name}':\n"
        for s in result.data:
            output += f"  {s['match_time']} - {s['team1']} vs {s['team2']} (Game: {s['game']})\n"
        return output

    if game:
        result = supabase.table("schedule")\
            .select("*")\
            .eq("game", game)\
            .execute()  
        if not result.data:
            return f"No schedule found for game '{game}'."
        output = f"Schedule for {game}:\n"
        for s in result.data:
            output += f"  {s['match_time']} - {s['team1']} vs {s['team2']}\n"   
        return output   
    
    result = supabase.table("schedule").select("*").execute()
    if not result.data:
        return "No schedule found."
    output = "Full tournament schedule:\n"
    for s in result.data:
        output += f"  {s['match_time']} - {s['team1']} vs {s['team2']} (Game: {s['game']})\n"
    return output   

# ── TOOL 7 ───────────────────────────────────────────

def send_confirmation_email(team_name: str, captain_name: str,
                             contact_email: str, game: str):
    """Send confirmation email when a team registers."""

    configuration = sib_api_v3_sdk.Configuration()
    configuration.api_key["api-key"] = os.environ["BREVO_API_KEY"]

    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(
        sib_api_v3_sdk.ApiClient(configuration)
    )

    email = sib_api_v3_sdk.SendSmtpEmail(
        to=[{"email": contact_email, "name": captain_name}],
        sender={"email": "shashank.kumar.3378@gmail.com", "name": "ArenaX"},
        subject=f"Registration Confirmed — {game} Tournament",
        html_content=f"""
        <h2>Hey {captain_name}!</h2>
        <p>Your team <strong>{team_name}</strong> has been registered
        for the <strong>{game}</strong> tournament.</p>
        <p>Status: <strong>Pending approval</strong></p>
        <p>We will email you once approved.</p>
        <br>
        <p>Good luck!</p>
        <p>— ArenaX Team</p>
        """
    )

    try:
        api_instance.send_transac_email(email)
        return f"Confirmation email sent to {contact_email}"
    except ApiException as e:
        return f"Failed to send email: {e}"
    
# ── TOOL 8 ───────────────────────────────────────────
import requests

def get_live_matches(game: str = None):
    """Get live and upcoming pro matches from PandaScore API."""
    
    headers = {
        "Authorization": f"Bearer {os.environ['PANDASCORE_API_KEY']}"
    }
    
    game_map = {
        "cs2":               "csgo",
        "valorant":          "valorant",
        "league of legends": "lol",
        "call of duty":      "codmw",
        "rocket league":     "rl",
    }
    
    if game:
        slug = game_map.get(game.lower())
        if not slug:
            return f"Live data not available for {game}. Try: CS2, Valorant, League of Legends, Call of Duty, Rocket League"
        url = f"https://api.pandascore.co/{slug}/matches/upcoming"
    else:
        url = "https://api.pandascore.co/matches/upcoming"
    
    response = requests.get(url, headers=headers, params={"per_page": 5})
    matches = response.json()
    
    if not matches or isinstance(matches, dict):
        return "No upcoming matches found right now."
    
    output = f"Upcoming matches"
    output += f" for {game}" if game else ""
    output += ":\n"
    
    for m in matches[:5]:
        name      = m.get("name", "TBD vs TBD")
        scheduled = m.get("scheduled_at", "TBD")
        league    = m.get("league", {}).get("name", "Unknown")
        if scheduled and scheduled != "TBD":
            scheduled = scheduled[:16].replace("T", " ")
        output += f"  {name} | {league} | {scheduled}\n"
    
    return output





# ── TEST ALL ──────────────────────────────────────────
if __name__ == "__main__":
    print("=== TEST ALL TOOLS ===\n")

    print("--- Tool 1: Get all tournaments ---")
    print(get_all_tournaments())

    print("\n--- Tool 2: Register a team ---")
    print(register_team(
        team_name="Team Dragon",
        captain_name="Rahul",
        contact_email="rahul@gmail.com",
        region="South India",
        game="Dota 2"
    ))

    print("\n--- Tool 3: Get all teams ---")
    print(get_all_teams())

    print("\n--- Tool 4: Check registration status ---")
    print(check_registration_status("Team Dragon"))
    
    print("\n--- Tool 5: Get prize information ---")
    print(get_prize_info("Dota 2"))

    print("\n--- Tool 6: Get schedule ---")
    print(get_schedule("Dota 2"))
    print(get_schedule(team_name="Team Phoenix"))

    print("\n--- Tool 7: Send confirmation email ---")
    print(send_confirmation_email(
        team_name="Team Dragon",
        captain_name="Rahul",
        contact_email="mehod54425@spotshops.com",
        game="Dota 2"
    ))

    print("\n--- Tool 8: Live matches ---")
    print(get_live_matches("valorant"))
    print(get_live_matches())