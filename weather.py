import sys
import argparse
import os
import json
import time

from dotenv import load_dotenv
import requests

load_dotenv()
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
CACHE_FILE = "cache.json"
CACHE_DURATION_SECONDS = 600 # 10 minutes

def get_weather_data(city, api_key, units="metric"):

    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE,"r") as f:
            try:
                cache_data = json.load(f)

                if city.lower() in cache_data:

                    city_cached = cache_data[city.lower()]
                    cached_timestamp =  city_cached.get("timestamp", 0)

                    current_time = time.time()

                    age_seconds = current_time - cached_timestamp

                    if age_seconds < CACHE_DURATION_SECONDS:
                        print(f"DEBUG: Cache hit for '{city}'. Using cached data.")
                        return city_cached["data"]
                    else:
                        print(f"DEBUG: Cache for '{city}' is stale. Fetching new data.")


            except json.JSONDecodeError:


                print("DEBUG: Cache file is empty or corrupted. A new one will be created.")
    print(f"DEBUG: Making a new API call for '{city}'.")

    request_url = f"{BASE_URL}?q={city}&appid={api_key}&units={units}"

    try:
        response = requests.get(request_url)
        
        response.raise_for_status()

        data = response.json()

        weather_info = {
            "city": data["name"],
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "description": data["weather"][0]["description"],
        }
        cache_data = {}
        if os.path.exists(CACHE_FILE):
             with open(CACHE_FILE, 'r') as f:
                try:
                    cache_data = json.load(f)
                except json.JSONDecodeError:
                    pass

        cache_data[city.lower()] = {
            "data": weather_info,
            "timestamp": time.time()
        }
        with open(CACHE_FILE, 'w') as f:
            json.dump(cache_data, f, indent=4)
        return weather_info

    except requests.exceptions.HTTPError as http_err:
        if http_err.response.status_code == 401:
            print("Error: Invalid API Key. Please check your API_KEY variable.")
        elif http_err.response.status_code == 404:
            print(f"Error: City not found. Please check the spelling of '{city}'.")
        else:
            print(f"An HTTP error occurred: {http_err}")
        return None
    except requests.exceptions.RequestException as e:
        print("Network erro: Could not connect to the weather service")
        print(f'Details: {e}')
        return None

def display_weather_data(data,units):

    unit_symbol = "°C" if units== "metric" else "°F"

    print() 
    print(f"Weather in {data['city']}:")
    print("-" * 20) 
    print(f"Temperature: {data['temperature']}{unit_symbol}")
    print(f"Humidity: {data['humidity']}%")
    print(f"Conditions: {data['description'].capitalize()}")
    print()

def main():

    parser = argparse.ArgumentParser(description="Get the current weather for specific city.")

    parser.add_argument("city", help="The name of the city to get weather for.")

    parser.add_argument(
        "--units",
        choices=["metric", "imperial"],
        default="metric",
        help="The units for temperature (metric=Celsius, imperial=Fahrenheit). Default: metric",
    )

    args = parser.parse_args()

    api_key = os.getenv("OPENWEATHER_API_KEY")

    if not api_key:
        print("Error: OPENWEATHER_API_KEY not found.")
        print("Please create a .env file and add your API key to it like this: OPENWEATHER_API_KEY=your_key_here")
        sys.exit(1)

    weather_data = get_weather_data(args.city, api_key, args.units)

    if weather_data:
        display_weather_data(weather_data, args.units)

if __name__ == "__main__":
    main()