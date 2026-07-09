# Weather GUI

OpenWeather API와 AirKorea API를 사용하는 tkinter 기반 날씨 앱입니다.

## 기능

- 도시별 현재 시간/날짜 (시차 반영, UTC 오프셋 표시)
- 현재 날씨 (날씨 아이콘, 설명, 기온, 체감온도, 습도)
- 한국 도시(서울, 부산) 검색 시 미세먼지(PM10) / 초미세먼지(PM2.5) 농도와 등급(좋음/보통/나쁨/매우나쁨) 표시
- 날씨와 대기질을 종합한 오늘의 외출 안내
- 인기 도시 바로가기 버튼

## 사전 준비

- Python 3.10 이상
- [OpenWeather API 키](https://openweathermap.org/api)
- [공공데이터포털 에어코리아 API 키](https://www.data.go.kr/data/15073861/openapi.do)

## 설치

```bash
pip install requests python-dotenv
```

## 환경변수

프로젝트 루트에 `.env` 파일을 만들고 아래 값을 채워주세요.

```
WEATHER_API_KEY=발급받은_openweather_api_key
AIRKOREA_API_KEY=발급받은_airkorea_api_key
```

`.env`는 `.gitignore`에 포함되어 있어 저장소에 커밋되지 않습니다.

## 실행

```bash
python main.py
```

## 파일 구성

- `main.py` — 메인 GUI 애플리케이션
- `air.py` — 에어코리아 대기질 조회 함수

## 참고

- 미세먼지 조회는 측정소 이름 기반이라, 현재는 인기 도시 목록 중 서울/부산에 대해서만 지원합니다. 다른 도시를 추가하려면 `main.py`의 `STATION_MAP`에 도시명과 측정소 이름을 매핑하면 됩니다.
