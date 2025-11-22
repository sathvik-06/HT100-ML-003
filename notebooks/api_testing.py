#!/usr/bin/env python3
"""
Supply Chain Oracle - API Testing
Standalone version that tests basic functionality
"""

import requests
import json
import time
from datetime import datetime

def main():
    print("🌐 Supply Chain Oracle - API Testing")
    print("=" * 50)
    
    base_url = "http://localhost:5000"
    
    # Check if server is running
    print("1. Checking if server is running...")
    try:
        response = requests.get(f"{base_url}/", timeout=5)
        if response.status_code == 200:
            print("✅ Server is running!")
        else:
            print(f"❌ Server returned status: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print("❌ Server is not running!")
        print("   Start the server with: python frontend/app.py")
        return
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return
    
    # Test basic endpoints
    endpoints = [
        ("/api/system/status", "GET", "System Status"),
        ("/api/ports", "GET", "Ports List"),
        ("/api/demo", "GET", "Demo")
    ]
    
    for endpoint, method, description in endpoints:
        print(f"\n2. Testing {description}...")
        try:
            if method == "GET":
                response = requests.get(f"{base_url}{endpoint}", timeout=10)
            else:
                response = requests.post(f"{base_url}{endpoint}", timeout=10)
                
            if response.status_code == 200:
                data = response.json()
                if data.get('success', True):
                    print(f"   ✅ {description}: Success")
                    if endpoint == "/api/ports":
                        ports = list(data.get('ports', {}).keys())[:3]
                        print(f"      Sample ports: {ports}")
                    elif endpoint == "/api/system/status":
                        status = data.get('status', 'unknown')
                        print(f"      System status: {status}")
                else:
                    print(f"   ❌ {description}: {data.get('error', 'Unknown error')}")
            else:
                print(f"   ❌ {description}: HTTP {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ {description} error: {e}")
    
    # Test prediction with a simple route
    print("\n3. Testing prediction...")
    test_prediction = {
        "start_port": "SIN",
        "end_port": "SHA", 
        "ship_speed": 20
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/predict",
            json=test_prediction,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('success', False):
                summary = data.get('route_summary', {})
                print(f"   ✅ Prediction successful!")
                print(f"      Total delay: {summary.get('total_predicted_delay', 'N/A')} hours")
                print(f"      Risk level: {summary.get('max_risk_level', 'N/A')}")
                print(f"      Viability: {summary.get('route_viability', 'N/A')}")
            else:
                print(f"   ❌ Prediction failed: {data.get('error', 'Unknown error')}")
        else:
            print(f"   ❌ Prediction HTTP error: {response.status_code}")
            
    except Exception as e:
        print(f"   ❌ Prediction error: {e}")
    
    print("\n🎉 API testing completed!")

def test_local_functions():
    """Test local functions without API"""
    print("\n🔧 Testing local functionality...")
    
    try:
        # Test basic Python functionality
        import pandas as pd
        import numpy as np
        
        # Create sample data
        data = {
            'wind_speed': [10, 15, 20, 25],
            'wave_height': [1.0, 2.0, 3.0, 4.0],
            'predicted_delay': [2, 5, 8, 12]
        }
        df = pd.DataFrame(data)
        
        print("✅ Pandas/Numpy working:")
        print(df)
        print(f"Correlation: {df['wind_speed'].corr(df['predicted_delay']):.3f}")
        
    except ImportError as e:
        print(f"⚠️ Data analysis packages not available: {e}")

if __name__ == '__main__':
    main()
    test_local_functions()