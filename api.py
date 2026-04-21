import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from agent import build_agent

app = FastAPI()

@app.get("/")
def serve_website():
    return FileResponse("index.html")


load_dotenv(override=True)

app = FastAPI()

# ── ALLOW WEBSITE TO CALL THIS API ───────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── ONE AGENT INSTANCE ────────────────────────────────
agent = build_agent()

# ── STORE CHAT HISTORY PER SESSION ───────────────────
sessions = {}

# ── REQUEST AND RESPONSE FORMAT ──────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

class ChatResponse(BaseModel):
    reply: str

# ── CHAT ENDPOINT ─────────────────────────────────────
@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    history = sessions.get(req.session_id, [])
    
    history.append(HumanMessage(content=req.message))
    
    response = agent.invoke({
        "messages": history
    })
    
    answer = response["messages"][-1].content
    
    history.append(AIMessage(content=answer))
    sessions[req.session_id] = history[-20:]
    
    return ChatResponse(reply=answer)

# ── HEALTH CHECK ──────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok"}