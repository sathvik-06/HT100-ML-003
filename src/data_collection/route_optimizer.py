import numpy as np
from geopy.distance import great_circle
from ..utils.logger import logger

class RouteOptimizer:
    def __init__(self):
        self.avoidance_threshold = 0.7
    
    def calculate_initial_route(self, start_coord, end_coord, num_points=10):
        """Calculate great circle route between two points"""
        try:
            # Simple great circle route approximation
            start_lat, start_lon = start_coord
            end_lat, end_lon = end_coord
            
            # Generate points along great circle
            lat_points = np.linspace(start_lat, end_lat, num_points)
            lon_points = np.linspace(start_lon, end_lon, num_points)
            
            route_coordinates = list(zip(lat_points, lon_points))
            
            logger.info(f"Initial route calculated with {len(route_coordinates)} points")
            return route_coordinates
            
        except Exception as e:
            logger.error(f"Error calculating initial route: {e}")
            return [start_coord, end_coord]
    
    def optimize_route_based_on_weather(self, initial_route, weather_data):
        """Adjust route based on weather conditions"""
        try:
            optimized_route = []
            
            for i, point in enumerate(initial_route):
                lat, lon = point
                
                # Find closest weather data point
                closest_weather = self.find_closest_weather(lat, lon, weather_data)
                
                if closest_weather and self.should_avoid_point(closest_weather):
                    # Adjust point to avoid bad weather
                    adjusted_point = self.adjust_point_avoidance(point, initial_route, i)
                    optimized_route.append(adjusted_point)
                    logger.info(f"Adjusted point {i} due to bad weather")
                else:
                    optimized_route.append(point)
            
            return optimized_route
            
        except Exception as e:
            logger.error(f"Error optimizing route: {e}")
            return initial_route
    
    def find_closest_weather(self, lat, lon, weather_data):
        """Find closest weather data point to given coordinates"""
        if not weather_data:
            return None
        
        min_distance = float('inf')
        closest_weather = None
        
        for weather in weather_data:
            weather_lat = weather['latitude']
            weather_lon = weather['longitude']
            distance = great_circle((lat, lon), (weather_lat, weather_lon)).kilometers
            
            if distance < min_distance:
                min_distance = distance
                closest_weather = weather
        
        return closest_weather if min_distance < 500 else None  # 500km threshold
    
    def should_avoid_point(self, weather_data):
        """Determine if a point should be avoided based on weather"""
        if not weather_data:
            return False
        
        risk_score = 0
        
        # High wind risk
        if weather_data['wind_speed'] > 15:  # m/s
            risk_score += 0.4
        elif weather_data['wind_speed'] > 10:
            risk_score += 0.2
        
        # Wave height risk
        if weather_data.get('wave_height', 0) > 3.0:  # meters
            risk_score += 0.4
        elif weather_data.get('wave_height', 0) > 1.5:
            risk_score += 0.2
        
        # Visibility risk
        if weather_data.get('visibility', 10) < 2:  # km
            risk_score += 0.2
        
        return risk_score >= self.avoidance_threshold
    
    def adjust_point_avoidance(self, point, route, index):
        """Adjust a point to avoid bad weather"""
        lat, lon = point
        
        # Simple adjustment: move perpendicular to route direction
        if index > 0 and index < len(route) - 1:
            prev_point = route[index - 1]
            next_point = route[index + 1]
            
            # Calculate route direction vector
            dir_lat = next_point[0] - prev_point[0]
            dir_lon = next_point[1] - prev_point[1]
            
            # Perpendicular vector (90 degree rotation)
            perp_lat = -dir_lon
            perp_lon = dir_lat
            
            # Normalize and scale
            magnitude = np.sqrt(perp_lat**2 + perp_lon**2)
            if magnitude > 0:
                perp_lat /= magnitude
                perp_lon /= magnitude
            
            # Adjust point (move 50km perpendicular)
            adjustment_degree = 0.5  # ~50km
            new_lat = lat + perp_lat * adjustment_degree
            new_lon = lon + perp_lon * adjustment_degree
            
            return (new_lat, new_lon)
        
        return point
    
    def calculate_alternative_routes(self, start_coord, end_coord, weather_data, num_alternatives=3):
        """Generate multiple alternative routes"""
        alternatives = []
        
        # Base great circle route
        base_route = self.calculate_initial_route(start_coord, end_coord)
        alternatives.append({
            'route': base_route,
            'type': 'Great Circle',
            'distance': self.calculate_route_distance(base_route),
            'weather_risk': self.calculate_route_weather_risk(base_route, weather_data)
        })
        
        # Generate some alternative paths
        for i in range(num_alternatives - 1):
            # Create slightly offset routes
            offset_factor = (i + 1) * 2  # degrees offset
            
            northern_route = self.create_offset_route(start_coord, end_coord, offset_factor)
            southern_route = self.create_offset_route(start_coord, end_coord, -offset_factor)
            
            for route, direction in [(northern_route, 'Northern'), (southern_route, 'Southern')]:
                alternatives.append({
                    'route': route,
                    'type': f'{direction} Detour',
                    'distance': self.calculate_route_distance(route),
                    'weather_risk': self.calculate_route_weather_risk(route, weather_data)
                })
        
        # Sort by combined score (distance + weather risk)
        for alt in alternatives:
            alt['score'] = alt['distance'] + (alt['weather_risk'] * 100)
        
        alternatives.sort(key=lambda x: x['score'])
        
        return alternatives
    
    def create_offset_route(self, start_coord, end_coord, offset_deg):
        """Create a route offset from the great circle"""
        start_lat, start_lon = start_coord
        end_lat, end_lon = end_coord
        
        # Simple offset by adjusting mid-point
        mid_lat = (start_lat + end_lat) / 2 + offset_deg
        mid_lon = (start_lon + end_lon) / 2
        
        route1 = self.calculate_initial_route(start_coord, (mid_lat, mid_lon), 5)
        route2 = self.calculate_initial_route((mid_lat, mid_lon), end_coord, 5)
        
        return route1[:-1] + route2  # Avoid duplicate mid-point
    
    def calculate_route_distance(self, route):
        """Calculate total distance of a route in nautical miles"""
        total_distance = 0
        for i in range(len(route) - 1):
            dist = great_circle(route[i], route[i + 1]).kilometers * 0.539957
            total_distance += dist
        return total_distance
    
    def calculate_route_weather_risk(self, route, weather_data):
        """Calculate weather risk score for a route"""
        if not weather_data:
            return 0.5  # Default medium risk
        
        total_risk = 0
        points_evaluated = 0
        
        for point in route:
            weather = self.find_closest_weather(point[0], point[1], weather_data)
            if weather:
                risk = self.calculate_point_risk(weather)
                total_risk += risk
                points_evaluated += 1
        
        return total_risk / points_evaluated if points_evaluated > 0 else 0.5
    
    def calculate_point_risk(self, weather_data):
        """Calculate risk score for a single point"""
        risk_score = 0
        
        # Wind risk (0-0.4)
        wind_speed = weather_data.get('wind_speed', 0)
        if wind_speed > 20:
            risk_score += 0.4
        elif wind_speed > 15:
            risk_score += 0.3
        elif wind_speed > 10:
            risk_score += 0.2
        elif wind_speed > 5:
            risk_score += 0.1
        
        # Wave risk (0-0.3)
        wave_height = weather_data.get('wave_height', 0)
        if wave_height > 4:
            risk_score += 0.3
        elif wave_height > 2.5:
            risk_score += 0.2
        elif wave_height > 1.5:
            risk_score += 0.1
        
        # Visibility risk (0-0.2)
        visibility = weather_data.get('visibility', 10)
        if visibility < 1:
            risk_score += 0.2
        elif visibility < 2:
            risk_score += 0.1
        
        # Precipitation risk (0-0.1)
        condition = weather_data.get('weather_condition', '').lower()
        if 'storm' in condition or 'hurricane' in condition:
            risk_score += 0.1
        
        return min(risk_score, 1.0)  # Cap at 1.0