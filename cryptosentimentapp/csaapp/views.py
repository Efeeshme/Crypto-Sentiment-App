import json
import os
import re
import requests
from django.conf import settings
from django.shortcuts import render, redirect
from openai import OpenAI, RateLimitError

# -----------------------------
# OpenAI Client
# -----------------------------
client = OpenAI(api_key=settings.OPENAI_API_KEY)


# -----------------------------
# Load coins from JSON
# -----------------------------
def load_coins_from_json():
    json_path = os.path.join(settings.BASE_DIR, "static/data/coins.json")
    with open(json_path, "r") as f:
        return json.load(f)


# -----------------------------
# Fetch Reddit data (real)
# -----------------------------
def fetch_reddit_posts(coin):
    headers = {"User-Agent": "sentiment-app/1.0"}
    url = f"https://www.reddit.com/search.json?q={coin}&limit=10"
    try:
        r = requests.get(url, headers=headers, timeout=5)
        data = r.json()
        return [
            post["data"]["title"]
            for post in data.get("data", {}).get("children", [])
        ]
    except:
        return []


# -----------------------------
# AI ANALYSIS (simple English + score)
# -----------------------------
def ai_analyze(text, coin):
    prompt = f"""
Analyze market sentiment for {coin}.

Use SIMPLE English.
Use only crucial technical words.
1 sentence for future prediction.

Return ONLY valid JSON:
{{
  "sentiment": "positive | neutral | negative",
  "score": number between -100 and 100,
  "summary": "2-3 simple sentences",
  "keywords": ["keyword1", "keyword2", "keyword3"]
}}

TEXT:
{text}
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
        )

        raw = response.choices[0].message.content.strip()

        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError("No JSON found")

        return json.loads(match.group())

    except RateLimitError:
        return {
            "sentiment": "unavailable",
            "score": 0,
            "summary": "AI analysis is temporarily unavailable.",
            "keywords": [],
        }

    except Exception as e:
        return {
            "sentiment": "error",
            "score": 0,
            "summary": f"Analysis error: {str(e)}",
            "keywords": [],
        }


# -----------------------------
# Pages
# -----------------------------
def user_input(request):
    coins = load_coins_from_json()
    return render(request, "csaapp/userinput.html", {"coins": coins})


def analyze(request):
    if request.method == "POST":
        coin = request.POST.get("coin")

        reddit_data = fetch_reddit_posts(coin)
        merged_text = " ".join(reddit_data)

        analysis = ai_analyze(merged_text, coin)

        request.session["coin"] = coin
        request.session["analysis"] = analysis

        return redirect("index")

    return redirect("user_input")


def index(request):
    return render(
        request,
        "csaapp/index.html",
        {
            "coin": request.session.get("coin"),
            "analysis": request.session.get("analysis"),
        },
    )