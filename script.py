import pandas as pd
import requests   
from datetime import date
from pathlib import Path
import json

URL = 'https://app.sensortower.com/api/ios/category_rankings'
CHART_TYPE = "grossing"
OUTPUT_JSON = Path("data.json")
OUTPUT_XLSX = Path("output.xlsx")
TIMEOUT = 30
HEADERS =  {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36" 
}

def make_request(
    category:int = 6008,
    offset:int = 0,
    limit:int  = 25,
    country:str =  'US',
    device: str =  'iphone',
    date_request: date | None = None,
) -> dict[str, list]:
    """Запрос по АПИ"""
    params = {
        'offset': offset,
        'limit': limit,
        'category': category, 
        'country': country,
        'date': str(date_request or date.today()),
        'device': device
    }

    try: 
        response = requests.get(URL, params=params, headers = HEADERS, timeout = TIMEOUT) 
        response.raise_for_status()
        return response.json().get("data", {})

    except requests.exceptions.Timeout as e:
        raise TimeoutError("Request timed out") from e

    except requests.exceptions.HTTPError as e:
        raise RuntimeError(f"HTTP error: {e}") from e

    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Request failed: {e}") from e
 

def parse_data(data: dict[str, list]) -> pd.DataFrame:
    """Парсинг данных в датфрейм"""
    rows = [
        {
            'type': app_types,
            'name': app['name'],
            'publisher_name': app['publisher_name'],
            'downloads': app.get('humanized_worldwide_last_month_downloads', {}).get('downloads', 0),
            'revenue': app.get('humanized_worldwide_last_month_revenue', {}).get('revenue', 0),
        }
        for app_types, apps in data.items() 
        for app in apps 
    ]     

    df = pd.DataFrame(rows)
    df['revenue_per_download'] = (df['revenue'] / df['downloads']).round(2)

    return df


def get_top(df:pd.DataFrame, chart_type:str = CHART_TYPE) ->pd.DataFrame:
    """Фильтрация топ приложений"""
    cols = ["name", "publisher_name", "downloads", "revenue", "revenue_per_download"]

    return   (df[df['type']==chart_type][cols]  
        .sort_values(by='revenue_per_download' , ascending=False))


def main() -> None:
    data = make_request() 

    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:  # сохранение json 
        json.dump(data, f, ensure_ascii=False, indent=4)

    df = parse_data(data)
    result = get_top(df)
    result.to_excel(OUTPUT_XLSX, index=False) # сохранение в файл

    top1 = result.iloc[0]
   
    print(f"Топ по цене за 1 скачивание - {top1['name']}. С выручкой за 1 скачивание = {top1['revenue_per_download']}")

if __name__ == "__main__":
    main()    