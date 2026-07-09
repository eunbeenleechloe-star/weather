import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("AIRKOREA_API_KEY")

def get_air_quality(station):
    url = "http://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getMsrstnAcctoRltmMesureDnsty"
    params = {
        "serviceKey": api_key,
        "returnType": "json",
        "stationName": station,
        "dataTerm": "DAILY",
        "ver": "1.0",
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

def main():
    station = "중구"   # 측정소 이름 (예: 중구, 강남구 등)
    data = get_air_quality(station)

    item = data["response"]["body"]["items"][0]
    print(f"측정소: {station}")
    print(f"측정시간: {item['dataTime']}")
    print(f"미세먼지(PM10): {item['pm10Value']} ㎍/㎥")
    print(f"초미세먼지(PM2.5): {item['pm25Value']} ㎍/㎥")

if __name__ == "__main__":
    main()