import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool

from tools import (
    get_all_tournaments,
    register_team,
    get_all_teams,
    check_registration_status,
    get_prize_info,
    get_schedule,
    send_confirmation_email,
    get_live_matches
)

load_dotenv()

# ── WRAP TOOLS FOR LANGCHAIN ─────────────────────────
tournament_tool = StructuredTool.from_function(
    func=get_all_tournaments,
    name="get_all_tournaments",
    description="Get all tournaments. Use when user asks about tournaments."
)

register_tool = StructuredTool.from_function(
    func=register_team,
    name="register_team",
    description="Register a new team. Needs: team_name, captain_name, contact_email, region, game."
)

teams_tool = StructuredTool.from_function(
    func=get_all_teams,
    name="get_all_teams",
    description="Get all registered teams. Can filter by game."
)

status_tool = StructuredTool.from_function(
    func=check_registration_status,
    name="check_registration_status",
    description="Check registration status of a team by team name."
)

prize_tool = StructuredTool.from_function(
    func=get_prize_info,
    name="get_prize_info",
    description="Get prize money info for a game or all games."
)

schedule_tool = StructuredTool.from_function(
    func=get_schedule,
    name="get_schedule",
    description="Get match schedule. Can filter by game or team name."
)

email_tool = StructuredTool.from_function(
    func=send_confirmation_email,
    name="send_confirmation_email",
    description="Send confirmation email to a team after registration."
)

live_tool = StructuredTool.from_function(
    func=get_live_matches,
    name="get_live_matches",
    description="Get live and upcoming pro matches from PandaScore API."
)

ALL_TOOLS = [
    tournament_tool,
    register_tool,
    teams_tool,
    status_tool,
    prize_tool,
    schedule_tool,
    email_tool,
    live_tool
]

# ── SYSTEM PROMPT ─────────────────────────────────────
SYSTEM_PROMPT = """You are ArenaX Bot, the official assistant for ArenaX gaming tournament.

You help users with registering teams, checking status, prizes, schedules and live matches.

VERY IMPORTANT REGISTRATION RULE:
When a user wants to register, ask ONE question at a time in this exact order:
1. "What is your team name?"
2. "What is your captain's name?"
3. "What is your contact email?"
4. "Which region are you from? (North India, South India, East India, West India, Central India)"
5. "Which game are you registering for? (Dota 2, CS2, Valorant, League of Legends, R6 Siege, Call of Duty, Rocket League, PUBG PC, PUBG Mobile, Apex Legends)"
6. Only after collecting ALL info, call register_team tool and send_confirmation_email tool.

Never ask multiple questions in one message.
Always wait for the user answer before asking the next question.
Be friendly, short and professional.
If you cannot help direct to admin@arenax.gg
"""

# ── BUILD AGENT ───────────────────────────────────────
def build_agent():
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=os.environ["OPENAI_API_KEY"]
    )
    agent = create_react_agent(llm, ALL_TOOLS, prompt=SYSTEM_PROMPT)
    return agent

# ── CHAT LOOP ─────────────────────────────────────────
if __name__ == "__main__":
    agent = build_agent()
    chat_history = []

    print("\n=== ArenaX Bot ===")
    print("Type 'quit' to exit\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ["quit", "exit"]:
            break
        if not user_input:
            continue

        chat_history.append(HumanMessage(content=user_input))

        response = agent.invoke({
            "messages": chat_history
        })

        answer = response["messages"][-1].content
        print(f"\nBot: {answer}\n")

        chat_history.append(AIMessage(content=answer))

        if len(chat_history) > 20:
            chat_history = chat_history[-20:]