import requests
import pandas as pd
from datetime import datetime, timedelta
import time
from ..utils.config import config
from ..utils.logger import logger

class WeatherCollector:
    def __init__(self):
        self.weather_config = config.get_weather_config()
        self.api_key = config.get_api_key('openweathermap')
        self.base_url = self.weather_config['base_url']
    
    def get_weather_at_point(self, lat, lon):
        """Get current weather data for a specific coordinate"""
        try:
            url = f"{self.base_url}/weather"
            params = {
                'lat': lat,
                'lon': lon,
                'appid': self.api_key,
                'units': 'metric'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            weather_data = {
                'timestamp': datetime.now(),
                'latitude': lat,
                'longitude': lon,
                'temperature': data['main']['temp'],
                'humidity': data['main']['humidity'],
                'pressure': data['main']['pressure'],
                'wind_speed': data['wind']['speed'],
                'wind_direction': data['wind'].get('deg', 0),
                'visibility': data.get('visibility', 10000) / 1000,  # Convert to km
                'weather_condition': data['weather'][0]['main'],
                'description': data['weather'][0]['description'],
                'cloudiness': data['clouds']['all']
            }
            
            logger.info(f"Weather data fetched for ({lat}, {lon})")
            return weather_data
            
        except Exception as e:
            logger.error(f"Error fetching weather data: {e}")
            return None
    
    def get_marine_weather(self, lat, lon):
        """Get marine-specific weather data (using openweathermap as fallback)"""
        # For marine data, we'll use stormglass.io (you can get free tier)
        try:
            # Fallback to regular weather API with marine parameters
            weather_data = self.get_weather_at_point(lat, lon)
            if weather_data:
                # Enhance with marine-specific estimates
                weather_data['wave_height'] = self.estimate_wave_height(weather_data['wind_speed'])
                weather_data['sea_condition'] = self.get_sea_condition(weather_data['wave_height'])
            
            return weather_data
            
        except Exception as e:
            logger.error(f"Error fetching marine weather: {e}")
            return None
    
    def estimate_wave_height(self, wind_speed):
        """Estimate wave height based on wind speed (simplified)"""
        # Simplified formula: wave height ≈ wind_speed² / 200
        return (wind_speed ** 2) / 200
    
    def get_sea_condition(self, wave_height):
        """Categorize sea conditions based on wave height"""
        if wave_height < 0.5:
            return "Calm"
        elif wave_height < 1.5:
            return "Slight"
        elif wave_height < 2.5:
            return "Moderate"
        elif wave_height < 4.0:
            return "Rough"
        else:
            return "Very Rough"
    
    def get_route_weather(self, route_coordinates, sample_points=5):
        """Get weather data along a shipping route"""
        weather_data = []
        
        # Sample points along the route
        if len(route_coordinates) > sample_points:
            step = len(route_coordinates) // sample_points
            sampled_points = route_coordinates[::step][:sample_points]
        else:
            sampled_points = route_coordinates
        
        for point in sampled_points:
            lat, lon = point
            weather = self.get_marine_weather(lat, lon)
            if weather:
                weather_data.append(weather)
            time.sleep(0.2)  # Rate limiting
        
        return weather_data

# Alternative marine weather using free Storm Glass API
class MarineWeatherCollector:
    def __init__(self):
        self.api_key = config.get_api_key('stormglass')  # Get free tier from stormglass.io
        self.base_url = "https://api.stormglass.io/v2"
    
    def get_marine_conditions(self, lat, lon):
        """Get real marine data from Storm Glass API"""
        try:
            headers = {
                'Authorization': self.api_key
            }
            
            params = {
                'lat': lat,
                'lng': lon,
                'params': 'waveHeight,waterTemperature,windSpeed,windDirection'
            }
            
            response = requests.get(f"{self.base_url}/weather/point", 
                                  headers=headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            marine_data = {
                'timestamp': datetime.now(),
                'latitude': lat,
                'longitude': lon,
                'wave_height': data['hours'][0]['waveHeight']['noaa'],
                'water_temperature': data['hours'][0]['waterTemperature']['noaa'],
                'wind_speed': data['hours'][0]['windSpeed']['noaa'],
                'wind_direction': data['hours'][0]['windDirection']['noaa'],
                'source': 'stormglass'
            }
            
            return marine_data
            
        except Exception as e:
            logger.warning(f"Storm Glass API failed, using fallback: {e}")
            # Fallback to OpenWeatherMap
            collector = WeatherCollector()
            return collector.get_marine_weather(lat, lon)