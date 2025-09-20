import os
import re
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import httpx

load_dotenv()

NAVER_CLIENT_ID = os.getenv("NAVER_CLIENT_ID")
NAVER_CLIENT_SECRET = os.getenv("NAVER_CLIENT_SECRET")

if not NAVER_CLIENT_ID or not NAVER_CLIENT_SECRET:
    raise RuntimeError("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET .env에 설정 필요")

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def clean_html(text: str) -> str:
    """네이버 뉴스 API가 주는 <b> 태그 제거"""
    return re.sub(r"</?[^>]+>", "", text)

@app.get("/api/news")
async def get_news(
    query: str = Query("범죄", description="검색어"),
    display: int = Query(10, ge=1, le=100, description="한 번에 가져올 뉴스 수 (최대 100)"),
    start: int = Query(1, ge=1, description="검색 시작 위치"),
    sort: str = Query("date", pattern="^(sim|date)$", description="정렬: sim(유사도), date(날짜)")
):
    base_url = "https://openapi.naver.com/v1/search/news.json"
    headers = {
        "X-Naver-Client-Id": NAVER_CLIENT_ID,
        "X-Naver-Client-Secret": NAVER_CLIENT_SECRET,
    }
    params = {
        "query": query,
        "display": display,
        "start": start,
        "sort": sort,
    }

    async with httpx.AsyncClient() as client:
        r = await client.get(base_url, headers=headers, params=params)
        r.raise_for_status()
        data = r.json()


    items = [
        {
            "title": clean_html(item["title"]),
            "description": clean_html(item["description"]),
            "link": item["link"],
            "originallink": item.get("originallink"),
            "pubDate": item["pubDate"],
        }
        for item in data.get("items", [])
    ]

    return {
        "lastBuildDate": data.get("lastBuildDate"),
        "total": data.get("total"),
        "items": items,
    }
