import os
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox

import requests
from dotenv import load_dotenv

from air import get_air_quality

load_dotenv()
api_key = os.getenv("WEATHER_API_KEY")

URL = "https://api.openweathermap.org/data/2.5/weather"

# 대표 측정소가 알려진 국내 도시만 매핑 (도시 목록에 있는 도시 기준)
STATION_MAP = {
    "Seoul": "중구",
    "Busan": "중구",
}

BG_COLOR = "#eaf6ff"
CARD_COLOR = "#ffffff"
ACCENT_COLOR = "#ff9f43"
TEXT_COLOR = "#2f4858"

WEATHER_EMOJI = {
    "Clear": "☀️",
    "Clouds": "⛅",
    "Rain": "🌧️",
    "Drizzle": "🌦️",
    "Thunderstorm": "⛈️",
    "Snow": "❄️",
    "Mist": "🌫️",
    "Fog": "🌫️",
    "Haze": "🌫️",
}


def get_emoji(main: str) -> str:
    return WEATHER_EMOJI.get(main, "🌈")


def fetch_weather(city: str) -> dict:
    params = {
        "q": city,
        "appid": api_key,
        "units": "metric",
        "lang": "kr",
    }
    response = requests.get(URL, params=params)
    response.raise_for_status()
    data = response.json()

    return {
        "main": data["weather"][0]["main"],
        "emoji": get_emoji(data["weather"][0]["main"]),
        "desc": data["weather"][0]["description"],
        "temp": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "tz_offset": data["timezone"],
        "country": data["sys"]["country"],
    }


GRADE_LEVEL = {"좋음": 0, "보통": 1, "나쁨": 2, "매우나쁨": 3}
GRADE_COLOR = {"좋음": "#3498db", "보통": "#2ecc71", "나쁨": "#f39c12", "매우나쁨": "#e74c3c"}


def grade_pm10(value: float) -> str:
    if value <= 30:
        return "좋음"
    if value <= 80:
        return "보통"
    if value <= 150:
        return "나쁨"
    return "매우나쁨"


def grade_pm25(value: float) -> str:
    if value <= 15:
        return "좋음"
    if value <= 35:
        return "보통"
    if value <= 75:
        return "나쁨"
    return "매우나쁨"


def fetch_air(city: str) -> dict | None:
    station = STATION_MAP.get(city)
    if station is None:
        return None

    try:
        data = get_air_quality(station)
        item = data["response"]["body"]["items"][0]
        pm10 = float(item["pm10Value"])
        pm25 = float(item["pm25Value"])
    except (KeyError, IndexError, ValueError, requests.exceptions.RequestException):
        return None

    pm10_grade = grade_pm10(pm10)
    pm25_grade = grade_pm25(pm25)
    return {
        "station": station,
        "pm10": pm10,
        "pm25": pm25,
        "pm10_grade": pm10_grade,
        "pm25_grade": pm25_grade,
        "level": max(GRADE_LEVEL[pm10_grade], GRADE_LEVEL[pm25_grade]),
    }


ADVICE_BY_LEVEL = {
    0: ("오늘은 외출하기 좋은 날이에요", "😊", "#2ecc71"),
    1: ("가볍게 외출하기 괜찮아요", "🙂", "#3498db"),
    2: ("외출을 줄이는 게 좋아요", "😐", "#f39c12"),
    3: ("외출을 자제하세요", "😷", "#e74c3c"),
}


def build_advice(weather_main: str, temp: float, air_level: int | None) -> tuple[str, str, str]:
    level = air_level if air_level is not None else 0
    notes = []

    if weather_main == "Thunderstorm":
        level = max(level, 3)
        notes.append("천둥번개 주의")
    elif weather_main in ("Rain", "Drizzle", "Snow"):
        level = max(level, 1)
        notes.append("우산을 챙기세요 ☂️")

    if temp >= 33:
        level = max(level, 2)
        notes.append("폭염 주의")
    elif temp <= -10:
        level = max(level, 2)
        notes.append("한파 주의")

    text, emoji, color = ADVICE_BY_LEVEL[level]
    if notes:
        text = text + " · " + ", ".join(notes)
    return text, emoji, color


city_tz_offset = None


def update_datetime():
    if city_tz_offset is not None:
        now = datetime.utcnow() + timedelta(seconds=city_tz_offset)
        weekday = ["월", "화", "수", "목", "금", "토", "일"][now.weekday()]
        sign = "+" if city_tz_offset >= 0 else "-"
        utc_str = f"UTC{sign}{abs(city_tz_offset) // 3600}"
        datetime_label.config(text=now.strftime(f"%Y년 %m월 %d일 ({weekday}) %H:%M:%S ({utc_str})"))
    root.after(1000, update_datetime)


def on_search():
    city = city_entry.get().strip()
    if not city:
        messagebox.showwarning("입력 필요", "도시 이름을 입력해 주세요. 🏙️")
        return

    try:
        info = fetch_weather(city)
    except requests.exceptions.HTTPError:
        messagebox.showerror("오류", f"'{city}'의 날씨 정보를 찾을 수 없어요 😥")
        return
    except requests.exceptions.RequestException:
        messagebox.showerror("오류", "네트워크 연결을 확인해 주세요 📡")
        return

    global city_tz_offset
    city_tz_offset = info["tz_offset"]

    emoji_label.config(text=info["emoji"])
    city_label.config(text=f"✨ {city} ✨")
    desc_label.config(text=info["desc"])
    temp_label.config(text=f"🌡️ {info['temp']}°C  (체감 {info['feels_like']}°C)")
    humidity_label.config(text=f"💧 습도 {info['humidity']}%")

    air = fetch_air(city) if info["country"] == "KR" else None

    if info["country"] == "KR":
        if air:
            pm10_chip.config(
                text=f"PM10\n{air['pm10']:.0f} ㎍/㎥\n{air['pm10_grade']}",
                bg=GRADE_COLOR[air["pm10_grade"]],
            )
            pm25_chip.config(
                text=f"PM2.5\n{air['pm25']:.0f} ㎍/㎥\n{air['pm25_grade']}",
                bg=GRADE_COLOR[air["pm25_grade"]],
            )
            pm_note_label.config(text="")
        else:
            pm10_chip.config(text="PM10\n측정 불가", bg="#b0bec5")
            pm25_chip.config(text="PM2.5\n측정 불가", bg="#b0bec5")
            pm_note_label.config(text="🌫️ 미세먼지 정보를 불러올 수 없어요")
        pm_frame.pack(pady=(10, 4))
        pm_note_label.pack(pady=(0, 2))
    else:
        pm_frame.pack_forget()
        pm_note_label.pack_forget()

    air_level = air["level"] if air else None
    advice_text, advice_emoji, advice_color = build_advice(info["main"], info["temp"], air_level)
    advice_label.config(text=f"{advice_emoji}  {advice_text}", bg=advice_color)


root = tk.Tk()
root.title("오늘의 날씨 🌤️")
root.geometry("460x780")
root.resizable(False, False)
root.configure(bg=BG_COLOR)

title_label = tk.Label(
    root, text="🌈 오늘의 날씨 🌈", font=("맑은 고딕", 18, "bold"), bg=BG_COLOR, fg=TEXT_COLOR
)
title_label.pack(pady=(20, 5))

datetime_label = tk.Label(root, text="", font=("맑은 고딕", 11), bg=BG_COLOR, fg=TEXT_COLOR)
datetime_label.pack(pady=(0, 15))

input_frame = tk.Frame(root, bg=BG_COLOR)
input_frame.pack(pady=5)

city_entry = tk.Entry(input_frame, font=("맑은 고딕", 12), width=16, justify="center")
city_entry.insert(0, "Seoul")
city_entry.pack(side=tk.LEFT, padx=5)
city_entry.bind("<Return>", lambda event: on_search())

search_button = tk.Button(
    input_frame,
    text="조회 🔍",
    font=("맑은 고딕", 11, "bold"),
    bg=ACCENT_COLOR,
    fg="white",
    activebackground="#ffb976",
    relief="flat",
    padx=10,
    command=on_search,
)
search_button.pack(side=tk.LEFT, padx=5)

POPULAR_CITIES = [
    ("🇰🇷 서울", "Seoul"),
    ("🇰🇷 부산", "Busan"),
    ("🇯🇵 도쿄", "Tokyo"),
    ("🇺🇸 뉴욕", "New York"),
    ("🇬🇧 런던", "London"),
    ("🇫🇷 파리", "Paris"),
    ("🇦🇺 시드니", "Sydney"),
    ("🇨🇳 베이징", "Beijing"),
]


def select_city(city: str):
    city_entry.delete(0, tk.END)
    city_entry.insert(0, city)
    on_search()


quick_frame = tk.Frame(root, bg=BG_COLOR)
quick_frame.pack(pady=(5, 0))

for index, (label, city) in enumerate(POPULAR_CITIES):
    tk.Button(
        quick_frame,
        text=label,
        font=("맑은 고딕", 9),
        bg="#ffffff",
        fg=TEXT_COLOR,
        activebackground="#dceefb",
        relief="flat",
        padx=6,
        pady=3,
        command=lambda c=city: select_city(c),
    ).grid(row=index // 4, column=index % 4, padx=3, pady=3)

card_frame = tk.Frame(root, bg=CARD_COLOR, highlightbackground="#dceefb", highlightthickness=2)
card_frame.pack(pady=20, padx=25, fill="both", expand=True)

city_label = tk.Label(card_frame, text="✨ 도시를 검색해 보세요 ✨", font=("맑은 고딕", 13, "bold"), bg=CARD_COLOR, fg=TEXT_COLOR)
city_label.pack(pady=(20, 5))

emoji_label = tk.Label(card_frame, text="🌤️", font=("Segoe UI Emoji", 48), bg=CARD_COLOR)
emoji_label.pack(pady=10)

desc_label = tk.Label(card_frame, text="", font=("맑은 고딕", 13), bg=CARD_COLOR, fg=TEXT_COLOR, wraplength=380)
desc_label.pack(pady=2)

temp_label = tk.Label(card_frame, text="", font=("맑은 고딕", 13), bg=CARD_COLOR, fg=TEXT_COLOR)
temp_label.pack(pady=2)

humidity_label = tk.Label(card_frame, text="", font=("맑은 고딕", 13), bg=CARD_COLOR, fg=TEXT_COLOR)
humidity_label.pack(pady=2)

pm_frame = tk.Frame(card_frame, bg=CARD_COLOR)

pm10_chip = tk.Label(
    pm_frame, text="", font=("맑은 고딕", 10, "bold"), fg="white",
    justify="center", width=14, padx=8, pady=8,
)
pm10_chip.pack(side=tk.LEFT, padx=6)

pm25_chip = tk.Label(
    pm_frame, text="", font=("맑은 고딕", 10, "bold"), fg="white",
    justify="center", width=14, padx=8, pady=8,
)
pm25_chip.pack(side=tk.LEFT, padx=6)

pm_note_label = tk.Label(card_frame, text="", font=("맑은 고딕", 10), bg=CARD_COLOR, fg=TEXT_COLOR)

advice_label = tk.Label(
    card_frame, text="", font=("맑은 고딕", 12, "bold"), fg="white",
    wraplength=380, justify="center", padx=14, pady=12,
)
advice_label.pack(pady=(14, 20), padx=20, fill="x", side=tk.BOTTOM)

update_datetime()
on_search()

if __name__ == "__main__":
    root.mainloop()
