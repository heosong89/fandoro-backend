from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from pydantic import BaseModel
from supabase import create_client
from dotenv import load_dotenv
import os

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class TimerCompleteRequest(BaseModel):
    user_id: int
    fandom_id: int
    season_id: int
    focus_minutes: int
    is_distraction_free: bool


@app.get("/")
def home():
    return {"message": "FanDoro API is running"}


@app.get("/test/fandoms")
def test_fandoms():
    response = supabase.table("fandoms").select("*").execute()
    return response.data

@app.get("/test/env")
def test_env():
    return {
        "has_url": SUPABASE_URL is not None,
        "has_key": SUPABASE_KEY is not None,
        "url": SUPABASE_URL,
        "url_looks_right": SUPABASE_URL.startswith("https://") and SUPABASE_URL.endswith(".supabase.co") if SUPABASE_URL else False
    }

@app.get("/rankings/current")
def get_current_ranking():
    response = (
        supabase.table("fandom_season_scores")
        .select("*")
        .order("total_points", desc=True)
        .execute()
    )

    return response.data

@app.post("/timer/complete")
def complete_timer(data: TimerCompleteRequest):
    if data.is_distraction_free:
        earned_points = 100
    else:
        earned_points = 30

    # 1. 공부 기록 저장
    supabase.table("study_logs").insert({
        "user_id": data.user_id,
        "fandom_id": data.fandom_id,
        "season_id": data.season_id,
        "focus_minutes": data.focus_minutes,
        "earned_points": earned_points,
        "is_distraction_free": data.is_distraction_free
    }).execute()

    # 2. 현재 팬덤 점수 가져오기
    score_response = (
        supabase.table("fandom_season_scores")
        .select("id, total_points")
        .eq("season_id", data.season_id)
        .eq("fandom_id", data.fandom_id)
        .single()
        .execute()
    )

    score_row = score_response.data
    new_total_points = score_row["total_points"] + earned_points

    # 3. 팬덤 점수 업데이트
    supabase.table("fandom_season_scores").update({
        "total_points": new_total_points
    }).eq("id", score_row["id"]).execute()

    return {
        "message": "timer completed",
        "earned_points": earned_points,
        "new_total_points": new_total_points
    }
