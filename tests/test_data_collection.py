import unittest
import sys
import os
import pandas as pd
from unittest.mock import patch, MagicMock

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_collection.weather_api import WeatherCollector, MarineWeatherCollector
from data_collection.maritime_api import ShippingDataCollector
from data_collection.route_optimizer import RouteOptimizer
from data_collection.data_cleaner import DataCleaner

class TestDataCollection(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures"""
        self.weather_collector = WeatherCollector()
        self.shipping_collector = ShippingDataCollector()
        self.route_optimizer = RouteOptimizer()
        self.data_cleaner = DataCleaner()
    
    @patch('data_collection.weather_api.requests.get')
    def test_weather_collection(self, mock_get):
        """Test weather data collection"""
        # Mock API response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            'main': {'temp': 15, 'humidity': 60, 'pressure': 1013},
            'wind': {'speed': 12, 'deg': 180},
            'visibility': 10000,
            'weather': [{'main': 'Clear', 'description': 'clear sky'}],
            'clouds': {'all': 20}
        }
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        # Test weather collection
        weather_data = self.weather_collector.get_weather_at_point(40.7128, -74.0060)
        
        self.assertIsNotNone(weather_data)
        self.assertEqual(weather_data['wind_speed'], 12)
        self.assertEqual(weather_data['weather_condition'], 'Clear')
    
    def test_route_calculation(self):
        """Test route calculation between two points"""
        start_coord = (40.7128, -74.0060)  # New York
        end_coord = (34.0522, -118.2437)   # Los Angeles
        
        route = self.route_optimizer.calculate_initial_route(start_coord, end_coord)
        
        self.assertIsInstance(route, list)
        self.assertGreater(len(route), 2)
        self.assertEqual(route[0], start_coord)
        self.assertEqual(route[-1], end_coord)
    
    def test_port_congestion_simulation(self):
        """Test port congestion data simulation"""
        congestion_data = self.shipping_collector.get_port_congestion('SIN')
        
        self.assertIsNotNone(congestion_data)
        self.assertIn('congestion_level', congestion_data)
        self.assertIn('waiting_time_hours', congestion_data)
        self.assertIn('port_code', congestion_data)
        self.assertEqual(congestion_data['port_code'], 'SIN')
    
    def test_route_distance_calculation(self):
        """Test distance calculation between ports"""
        distance = self.shipping_collector.calculate_distance(
            40.7128, -74.0060,  # New York
            34.0522, -118.2437   # Los Angeles
        )
        
        self.assertIsInstance(distance, float)
        self.assertGreater(distance, 1000)  # Should be substantial distance
    
    def test_data_cleaning(self):
        """Test weather data cleaning"""
        # Create sample weather data with some issues
        sample_data = [
            {
                'timestamp': '2024-01-01 12:00:00',
                'latitude': 40.7128,
                'longitude': -74.0060,
                'temperature': 15,
                'humidity': 60,
                'wind_speed': 12,
                'visibility': 10
            },
            {
                'timestamp': '2024-01-01 12:00:00',
                'latitude': 91.0,  # Invalid latitude
                'longitude': -74.0060,
                'temperature': None,  # Missing value
                'humidity': 65,
                'wind_speed': 15,
                'visibility': 8
            }
        ]
        
        cleaned_df = self.data_cleaner.clean_weather_data(sample_data)
        
        self.assertIsInstance(cleaned_df, pd.DataFrame)
        self.assertEqual(len(cleaned_df), 1)  # Should remove invalid row
    
    def test_route_optimization(self):
        """Test route optimization with weather data"""
        # Create sample route and weather data
        route = [(40.0, -70.0), (41.0, -71.0), (42.0, -72.0)]
        weather_data = [
            {
                'latitude': 41.0,
                'longitude': -71.0,
                'wind_speed': 25,  # High wind
                'wave_height': 4.0,  # High waves
                'visibility': 2
            }
        ]
        
        optimized_route = self.route_optimizer.optimize_route_based_on_weather(route, weather_data)
        
        self.assertIsInstance(optimized_route, list)
        self.assertEqual(len(optimized_route), len(route))
    
    def test_marine_weather_estimation(self):
        """Test marine weather parameter estimation"""
        weather_data = {'wind_speed': 15}
        
        wave_height = self.weather_collector.estimate_wave_height(weather_data['wind_speed'])
        sea_condition = self.weather_collector.get_sea_condition(wave_height)
        
        self.assertIsInstance(wave_height, float)
        self.assertIn(sea_condition, ['Calm', 'Slight', 'Moderate', 'Rough', 'Very Rough'])
    
    def test_alternative_routes_generation(self):
        """Test generation of alternative routes"""
        start_coord = (40.7128, -74.0060)
        end_coord = (34.0522, -118.2437)
        
        alternatives = self.route_optimizer.calculate_alternative_routes(
            start_coord, end_coord, [], num_alternatives=2
        )
        
        self.assertIsInstance(alternatives, list)
        self.assertEqual(len(alternatives), 3)  # Base + 2 alternatives
    
    def test_risk_calculation(self):
        """Test risk calculation for weather conditions"""
        weather_data = {
            'wind_speed': 18,
            'wave_height': 3.5,
            'visibility': 1.5
        }
        
        risk_score = self.route_optimizer.calculate_point_risk(weather_data)
        
        self.assertIsInstance(risk_score, float)
        self.assertGreaterEqual(risk_score, 0)
        self.assertLessEqual(risk_score, 1.0)

if __name__ == '__main__':
    unittest.main()