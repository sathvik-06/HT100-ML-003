import requests
import pandas as pd
from datetime import datetime
import json
from ..utils.config import config
from ..utils.logger import logger

class ShippingDataCollector:
    def __init__(self):
        self.marine_traffic_key = config.get_api_key('marinetraffic')
    
    def get_port_congestion(self, port_code):
        """Get port congestion data (simulated for now)"""
        # Note: Real port congestion data usually requires paid APIs
        # This is a simulation that can be replaced with actual API calls
        
        try:
            # Simulated port congestion based on time and random factors
            import random
            from datetime import datetime
            
            hour = datetime.now().hour
            
            # Base congestion patterns
            if 6 <= hour <= 10:  # Morning rush
                base_congestion = random.uniform(0.6, 0.9)
            elif 14 <= hour <= 18:  # Afternoon peak
                base_congestion = random.uniform(0.7, 0.95)
            else:
                base_congestion = random.uniform(0.3, 0.7)
            
            congestion_data = {
                'port_code': port_code,
                'congestion_level': base_congestion,
                'waiting_time_hours': base_congestion * 24,
                'vessels_in_queue': int(base_congestion * 15),
                'timestamp': datetime.now(),
                'source': 'simulated'
            }
            
            logger.info(f"Port congestion data generated for {port_code}")
            return congestion_data
            
        except Exception as e:
            logger.error(f"Error getting port congestion: {e}")
            return None
    
    def get_ship_position(self, ship_imo):
        """Get current ship position (simulated)"""
        # In real implementation, use MarineTraffic API or similar
        try:
            # Simulated ship data
            import random
            
            positions = {
                'current_lat': random.uniform(-60, 60),
                'current_lon': random.uniform(-180, 180),
                'speed_knots': random.uniform(10, 25),
                'heading': random.uniform(0, 360),
                'status': 'Underway',
                'last_update': datetime.now()
            }
            
            return positions
            
        except Exception as e:
            logger.error(f"Error getting ship position: {e}")
            return None
    
    def get_route_info(self, start_port, end_port):
        """Get basic route information between two ports"""
        # Using free port database or geocoding
        try:
            # Sample major ports coordinates
            port_database = {
                'SIN': {'name': 'Singapore', 'lat': 1.2649, 'lon': 103.8220},
                'SHA': {'name': 'Shanghai', 'lat': 31.2304, 'lon': 121.4737},
                'RTM': {'name': 'Rotterdam', 'lat': 51.9244, 'lon': 4.4777},
                'DXB': {'name': 'Dubai', 'lat': 25.2769, 'lon': 55.2962},
                'LAX': {'name': 'Los Angeles', 'lat': 33.9416, 'lon': -118.4085},
                'JKT': {'name': 'Jakarta', 'lat': -6.2088, 'lon': 106.8456}
            }
            
            start_data = port_database.get(start_port, {'lat': 0, 'lon': 0, 'name': start_port})
            end_data = port_database.get(end_port, {'lat': 0, 'lon': 0, 'name': end_port})
            
            route_info = {
                'start_port': start_data['name'],
                'end_port': end_data['name'],
                'start_lat': start_data['lat'],
                'start_lon': start_data['lon'],
                'end_lat': end_data['lat'],
                'end_lon': end_data['lon'],
                'distance_nautical_miles': self.calculate_distance(
                    start_data['lat'], start_data['lon'],
                    end_data['lat'], end_data['lon']
                )
            }
            
            return route_info
            
        except Exception as e:
            logger.error(f"Error getting route info: {e}")
            return None
    
    def calculate_distance(self, lat1, lon1, lat2, lon2):
        """Calculate great-circle distance between two points"""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth radius in kilometers
        
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        distance_km = R * c
        distance_nautical = distance_km * 0.539957  # Convert to nautical miles
        
        return distance_nautical

# Free alternative using OpenSeaMap
class OpenSeaMapCollector:
    def __init__(self):
        self.base_url = "https://tiles.openseamap.org/seamark"
    
    def get_nautical_chart(self, bbox):
        """Get nautical chart data for an area"""
        try:
            # This would integrate with OpenSeaMap tiles
            # For now, return basic marine information
            chart_data = {
                'bbox': bbox,
                'nautical_info': 'Basic marine routes available',
                'hazards': [],
                'depth_info': 'Standard shipping lanes'
            }
            return chart_data
        except Exception as e:
            logger.error(f"Error getting nautical chart: {e}")
            return None