import pandas as pd
import numpy as np
from datetime import datetime
from ..utils.logger import logger

class DataCleaner:
    def __init__(self):
        self.weather_columns = [
            'timestamp', 'latitude', 'longitude', 'temperature', 'humidity',
            'pressure', 'wind_speed', 'wind_direction', 'visibility',
            'weather_condition', 'description', 'cloudiness', 'wave_height',
            'sea_condition'
        ]
    
    def clean_weather_data(self, weather_data_list):
        """Clean and validate weather data"""
        try:
            if not weather_data_list:
                return pd.DataFrame()
            
            df = pd.DataFrame(weather_data_list)
            
            # Handle missing values
            numeric_columns = ['temperature', 'humidity', 'pressure', 'wind_speed', 
                             'wind_direction', 'visibility', 'cloudiness', 'wave_height']
            
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    # Fill missing values with column mean
                    df[col].fillna(df[col].mean(), inplace=True)
            
            # Validate coordinate ranges
            df = df[
                (df['latitude'].between(-90, 90)) & 
                (df['longitude'].between(-180, 180))
            ]
            
            # Remove duplicates based on coordinates and timestamp
            df = df.drop_duplicates(subset=['latitude', 'longitude', 'timestamp'])
            
            logger.info(f"Weather data cleaned: {len(df)} valid records")
            return df
            
        except Exception as e:
            logger.error(f"Error cleaning weather data: {e}")
            return pd.DataFrame()
    
    def clean_route_data(self, route_data):
        """Clean and validate route data"""
        try:
            cleaned_route = []
            
            for point in route_data:
                if isinstance(point, (list, tuple)) and len(point) == 2:
                    lat, lon = point
                    if (-90 <= lat <= 90) and (-180 <= lon <= 180):
                        cleaned_route.append((float(lat), float(lon)))
            
            logger.info(f"Route data cleaned: {len(cleaned_route)} valid points")
            return cleaned_route
            
        except Exception as e:
            logger.error(f"Error cleaning route data: {e}")
            return []
    
    def merge_data_sources(self, weather_df, route_coordinates, port_data=None):
        """Merge all data sources into a unified dataset"""
        try:
            # Create route DataFrame
            route_df = pd.DataFrame(route_coordinates, columns=['route_lat', 'route_lon'])
            route_df['point_id'] = range(len(route_df))
            
            # Merge weather data with closest route points
            merged_data = []
            
            for _, route_point in route_df.iterrows():
                route_lat, route_lon = route_point['route_lat'], route_point['route_lon']
                
                # Find closest weather data
                closest_weather = self.find_closest_weather_to_point(
                    weather_df, route_lat, route_lon
                )
                
                if not closest_weather.empty:
                    merged_point = {
                        'point_id': route_point['point_id'],
                        'route_lat': route_lat,
                        'route_lon': route_lon,
                        'distance_from_weather_km': closest_weather['distance_km'],
                        **closest_weather.to_dict()
                    }
                    merged_data.append(merged_point)
            
            merged_df = pd.DataFrame(merged_data)
            
            logger.info(f"Data merged: {len(merged_df)} combined records")
            return merged_df
            
        except Exception as e:
            logger.error(f"Error merging data: {e}")
            return pd.DataFrame()
    
    def find_closest_weather_to_point(self, weather_df, target_lat, target_lon):
        """Find closest weather data point to target coordinates"""
        if weather_df.empty:
            return pd.Series()
        
        try:
            from geopy.distance import great_circle
            
            distances = []
            for _, row in weather_df.iterrows():
                dist = great_circle(
                    (target_lat, target_lon), 
                    (row['latitude'], row['longitude'])
                ).kilometers
                distances.append(dist)
            
            min_idx = np.argmin(distances)
            closest_weather = weather_df.iloc[min_idx].copy()
            closest_weather['distance_km'] = distances[min_idx]
            
            return closest_weather
            
        except Exception as e:
            logger.error(f"Error finding closest weather: {e}")
            return pd.Series()
    
    def prepare_ml_features(self, merged_df):
        """Prepare features for machine learning"""
        try:
            features_df = merged_df.copy()
            
            # Create time-based features
            if 'timestamp' in features_df.columns:
                features_df['timestamp'] = pd.to_datetime(features_df['timestamp'])
                features_df['hour'] = features_df['timestamp'].dt.hour
                features_df['day_of_week'] = features_df['timestamp'].dt.dayofweek
                features_df['is_weekend'] = features_df['day_of_week'].isin([5, 6]).astype(int)
            
            # Create weather risk features
            features_df['wind_risk'] = features_df['wind_speed'].apply(
                lambda x: 1 if x > 15 else (0.5 if x > 10 else 0)
            )
            features_df['wave_risk'] = features_df['wave_height'].apply(
                lambda x: 1 if x > 3 else (0.5 if x > 1.5 else 0)
            )
            features_df['visibility_risk'] = features_df['visibility'].apply(
                lambda x: 1 if x < 2 else 0
            )
            
            # Combined risk score
            features_df['combined_risk'] = (
                features_df['wind_risk'] + 
                features_df['wave_risk'] + 
                features_df['visibility_risk']
            ) / 3
            
            # Select final features for ML
            ml_features = [
                'wind_speed', 'wave_height', 'visibility', 'cloudiness',
                'wind_risk', 'wave_risk', 'visibility_risk', 'combined_risk',
                'hour', 'day_of_week', 'is_weekend', 'distance_from_weather_km'
            ]
            
            # Keep only available features
            available_features = [f for f in ml_features if f in features_df.columns]
            final_df = features_df[available_features]
            
            # Fill any remaining missing values
            final_df = final_df.fillna(final_df.mean())
            
            logger.info(f"ML features prepared: {final_df.shape}")
            return final_df
            
        except Exception as e:
            logger.error(f"Error preparing ML features: {e}")
            return pd.DataFrame()