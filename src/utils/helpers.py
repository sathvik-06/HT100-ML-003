"""
Utility helper functions for Supply Chain Oracle
"""

import math
from datetime import datetime, timedelta
from typing import List, Tuple, Dict, Any
import random
import hashlib

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points using Haversine formula
    Returns distance in kilometers
    """
    # Earth radius in kilometers
    R = 6371.0
    
    # Convert degrees to radians
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    # Differences
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    # Haversine formula
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = R * c
    
    return distance

def format_duration(hours: float) -> str:
    """
    Format duration in hours to human readable string
    """
    if hours < 1:
        minutes = hours * 60
        return f"{minutes:.0f} minutes"
    elif hours < 24:
        return f"{hours:.1f} hours"
    else:
        days = hours / 24
        remaining_hours = hours % 24
        if remaining_hours > 0:
            return f"{days:.0f} days {remaining_hours:.0f} hours"
        else:
            return f"{days:.0f} days"

def generate_shipment_id() -> str:
    """
    Generate unique shipment ID
    Format: SHP-YYYYMMDD-XXXXX
    """
    timestamp = datetime.now().strftime("%Y%m%d")
    random_suffix = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=5))
    return f"SHP-{timestamp}-{random_suffix}"

def validate_coordinates(lat: float, lon: float) -> bool:
    """
    Validate latitude and longitude coordinates
    """
    return (-90 <= lat <= 90) and (-180 <= lon <= 180)

def calculate_eta(distance_km: float, speed_knots: float, delay_hours: float = 0) -> datetime:
    """
    Calculate Estimated Time of Arrival
    """
    # Convert distance to nautical miles
    distance_nautical = distance_km * 0.539957
    
    # Calculate base travel time
    base_hours = distance_nautical / speed_knots
    
    # Add delay
    total_hours = base_hours + delay_hours
    
    # Calculate ETA
    eta = datetime.now() + timedelta(hours=total_hours)
    
    return eta

def risk_to_color(risk_level: str) -> str:
    """
    Convert risk level to color code
    """
    color_map = {
        'low': '#28a745',      # Green
        'medium': '#ffc107',   # Yellow
        'high': '#fd7e14',     # Orange
        'critical': '#dc3545'  # Red
    }
    return color_map.get(risk_level.lower(), '#6c757d')  # Default gray

def normalize_value(value: float, min_val: float, max_val: float) -> float:
    """
    Normalize value to 0-1 range
    """
    if max_val == min_val:
        return 0.5  # Default middle value
    return (value - min_val) / (max_val - min_val)

def is_business_hours(timestamp: datetime) -> bool:
    """
    Check if given timestamp is during business hours (9 AM - 5 PM)
    """
    return 9 <= timestamp.hour < 17

def get_season(date: datetime) -> str:
    """
    Get season based on date (Northern Hemisphere)
    """
    month = date.month
    if month in [12, 1, 2]:
        return "winter"
    elif month in [3, 4, 5]:
        return "spring"
    elif month in [6, 7, 8]:
        return "summer"
    else:  # 9, 10, 11
        return "autumn"

def calculate_fuel_consumption(distance_km: float, speed_knots: float, ship_type: str = "container") -> float:
    """
    Calculate estimated fuel consumption in tons
    """
    # Base consumption rates (tons per nautical mile)
    consumption_rates = {
        "container": 0.0008,
        "tanker": 0.0012,
        "bulk_carrier": 0.0010,
        "general_cargo": 0.0006
    }
    
    rate = consumption_rates.get(ship_type, 0.0008)
    distance_nautical = distance_km * 0.539957
    
    # Adjust for speed (higher speed = more fuel)
    speed_factor = 1 + (speed_knots - 15) * 0.05  # 5% increase per knot over 15
    
    fuel_consumption = distance_nautical * rate * speed_factor
    
    return max(fuel_consumption, 0.1)  # Minimum 0.1 tons

def calculate_carbon_emissions(fuel_consumption: float) -> float:
    """
    Calculate CO2 emissions from fuel consumption
    Average: 3.1 tons CO2 per ton of fuel
    """
    return fuel_consumption * 3.1

def generate_route_hash(start_port: str, end_port: str, ship_speed: float) -> str:
    """
    Generate unique hash for route configuration
    """
    route_string = f"{start_port}-{end_port}-{ship_speed}"
    return hashlib.md5(route_string.encode()).hexdigest()[:8]

def format_currency(amount: float, currency: str = "USD") -> str:
    """
    Format currency amount
    """
    if currency == "USD":
        return f"${amount:,.2f}"
    elif currency == "EUR":
        return f"€{amount:,.2f}"
    else:
        return f"{amount:,.2f} {currency}"

def calculate_delay_cost(delay_hours: float, ship_daily_cost: float = 50000) -> float:
    """
    Calculate cost of delay based on daily ship operating cost
    """
    daily_cost = ship_daily_cost
    hourly_cost = daily_cost / 24
    return delay_hours * hourly_cost

def get_weather_impact_level(wind_speed: float, wave_height: float, visibility: float) -> str:
    """
    Calculate overall weather impact level
    """
    impact_score = 0
    
    # Wind impact
    if wind_speed > 25:
        impact_score += 3
    elif wind_speed > 15:
        impact_score += 2
    elif wind_speed > 8:
        impact_score += 1
    
    # Wave impact
    if wave_height > 4:
        impact_score += 3
    elif wave_height > 2.5:
        impact_score += 2
    elif wave_height > 1.5:
        impact_score += 1
    
    # Visibility impact
    if visibility < 1:
        impact_score += 2
    elif visibility < 5:
        impact_score += 1
    
    # Determine impact level
    if impact_score >= 5:
        return "severe"
    elif impact_score >= 3:
        return "moderate"
    elif impact_score >= 1:
        return "light"
    else:
        return "minimal"

def parse_port_code(port_code: str) -> Dict[str, str]:
    """
    Parse port code and return port information
    """
    port_database = {
        "SIN": {"name": "Singapore", "country": "Singapore", "region": "Asia"},
        "SHA": {"name": "Shanghai", "country": "China", "region": "Asia"},
        "RTM": {"name": "Rotterdam", "country": "Netherlands", "region": "Europe"},
        "DXB": {"name": "Dubai", "country": "UAE", "region": "Middle East"},
        "LAX": {"name": "Los Angeles", "country": "USA", "region": "North America"},
        "JKT": {"name": "Jakarta", "country": "Indonesia", "region": "Asia"},
        "NYC": {"name": "New York", "country": "USA", "region": "North America"},
        "LON": {"name": "London", "country": "UK", "region": "Europe"},
        "HKG": {"name": "Hong Kong", "country": "China", "region": "Asia"},
        "SYD": {"name": "Sydney", "country": "Australia", "region": "Oceania"}
    }
    
    return port_database.get(port_code.upper(), {"name": port_code, "country": "Unknown", "region": "Unknown"})

def is_weekend(date: datetime) -> bool:
    """
    Check if date is weekend
    """
    return date.weekday() >= 5  # 5 = Saturday, 6 = Sunday

def calculate_time_savings(original_delay: float, optimized_delay: float) -> Dict[str, Any]:
    """
    Calculate time savings from optimization
    """
    savings = original_delay - optimized_delay
    percentage = (savings / original_delay * 100) if original_delay > 0 else 0
    
    return {
        "hours_saved": max(savings, 0),
        "percentage_saved": percentage,
        "improvement": "significant" if percentage > 20 else "moderate" if percentage > 10 else "minimal"
    }