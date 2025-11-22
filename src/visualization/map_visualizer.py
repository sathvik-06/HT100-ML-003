from flask import Flask, jsonify, render_template_string, request
import random
import math
from datetime import datetime

app = Flask(__name__)

# HTML with Leaflet maps
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Supply Chain Oracle - Live Maps</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <style>
        body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1400px; margin: 0 auto; }
        .header { background: linear-gradient(135deg, #667eea, #764ba2); color: white; padding: 30px; border-radius: 10px; margin-bottom: 20px; }
        .controls { background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
        .btn { background: #667eea; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; margin: 5px; }
        .map-container { display: flex; gap: 20px; }
        .map { flex: 2; height: 500px; background: white; border-radius: 10px; overflow: hidden; }
        .results { flex: 1; background: white; padding: 20px; border-radius: 10px; }
        #map { height: 100%; width: 100%; }
        .route-info { margin: 10px 0; padding: 10px; border-left: 4px solid; }
        .risk-low { border-color: #28a745; background: #d4edda; }
        .risk-medium { border-color: #ffc107; background: #fff3cd; }
        .risk-high { border-color: #fd7e14; background: #ffe5d0; }
        .risk-critical { border-color: #dc3545; background: #f8d7da; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚢 Supply Chain Oracle</h1>
            <p>Live Route Visualization with Interactive Maps</p>
        </div>

        <div class="controls">
            <h3>📍 Select Route</h3>
            <button class="btn" onclick="showRoute('SIN', 'SHA')">Singapore → Shanghai</button>
            <button class="btn" onclick="showRoute('RTM', 'DXB')">Rotterdam → Dubai</button>
            <button class="btn" onclick="showRoute('LAX', 'JKT')">Los Angeles → Jakarta</button>
            <button class="btn" onclick="showRoute('NYC', 'LON')">New York → London</button>
            
            <div style="margin-top: 15px;">
                <input type="text" id="startPort" placeholder="Start Port" value="SIN">
                <input type="text" id="endPort" placeholder="End Port" value="SHA">
                <button class="btn" onclick="customRoute()">Custom Route</button>
            </div>
        </div>

        <div class="map-container">
            <div class="map">
                <div id="map"></div>
            </div>
            <div class="results" id="results">
                <h3>Route Information</h3>
                <p>Select a route to see details...</p>
            </div>
        </div>
    </div>

    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        // Initialize map
        var map = L.map('map').setView([20, 0], 2);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(map);

        // Route layers
        var routeLayers = {
            original: null,
            optimized: null,
            markers: []
        };

        function clearMap() {
            if (routeLayers.original) map.removeLayer(routeLayers.original);
            if (routeLayers.optimized) map.removeLayer(routeLayers.optimized);
            routeLayers.markers.forEach(marker => map.removeLayer(marker));
            routeLayers.markers = [];
        }

        function showRoute(start, end) {
            fetch(`/api/route/${start}/${end}`)
                .then(response => response.json())
                .then(data => displayRoute(data));
        }

        function customRoute() {
            const start = document.getElementById('startPort').value;
            const end = document.getElementById('endPort').value;
            showRoute(start, end);
        }

        function displayRoute(data) {
            clearMap();
            
            // Display route information
            displayRouteInfo(data);
            
            // Draw original route
            if (data.original_route && data.original_route.coordinates) {
                routeLayers.original = L.polyline(data.original_route.coordinates, {
                    color: 'red',
                    weight: 4,
                    opacity: 0.7,
                    dashArray: '10, 10'
                }).addTo(map);
                
                // Add start/end markers for original route
                addPortMarker(data.original_route.coordinates[0], data.ports[data.start_port].name, 'start');
                addPortMarker(data.original_route.coordinates[data.original_route.coordinates.length-1], data.ports[data.end_port].name, 'end');
            }
            
            // Draw optimized route
            if (data.optimized_route && data.optimized_route.coordinates) {
                routeLayers.optimized = L.polyline(data.optimized_route.coordinates, {
                    color: 'green',
                    weight: 4,
                    opacity: 0.7
                }).addTo(map);
                
                // Add weather markers
                data.weather_zones.forEach(zone => {
                    addWeatherMarker(zone, data.optimized_route.coordinates);
                });
            }
            
            // Fit map to show all routes
            if (routeLayers.original && routeLayers.optimized) {
                const bounds = L.latLngBounds(
                    routeLayers.original.getBounds().extend(routeLayers.optimized.getBounds())
                );
                map.fitBounds(bounds, { padding: [20, 20] });
            }
        }

        function addPortMarker(coords, name, type) {
            const color = type === 'start' ? 'blue' : 'green';
            const icon = L.divIcon({
                className: 'custom-div-icon',
                html: `<div style="background-color: ${color}; width: 20px; height: 20px; border-radius: 50%; border: 3px solid white;"></div>`,
                iconSize: [20, 20],
                iconAnchor: [10, 10]
            });
            
            const marker = L.marker(coords, { icon: icon })
                .addTo(map)
                .bindPopup(`<strong>${type.toUpperCase()}:</strong> ${name}`);
            routeLayers.markers.push(marker);
        }

        function addWeatherMarker(zone, routeCoords) {
            // Find position along route for weather marker
            const positionIndex = Math.floor(zone.position_percent * routeCoords.length / 100);
            const position = routeCoords[Math.min(positionIndex, routeCoords.length-1)];
            
            const icon = L.divIcon({
                className: 'weather-icon',
                html: `<div style="background-color: ${zone.color}; width: 30px; height: 30px; border-radius: 50%; border: 2px solid white; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold;">${zone.symbol}</div>`,
                iconSize: [30, 30],
                iconAnchor: [15, 15]
            });
            
            const marker = L.marker(position, { icon: icon })
                .addTo(map)
                .bindPopup(`
                    <strong>Weather Zone</strong><br>
                    Condition: ${zone.condition}<br>
                    Severity: ${zone.severity}<br>
                    Impact: ${zone.impact} hours
                `);
            routeLayers.markers.push(marker);
        }

        function displayRouteInfo(data) {
            const riskClass = `risk-${data.optimized_route.risk_level}`;
            document.getElementById('results').innerHTML = `
                <h3>🗺️ Route: ${data.start_port} → ${data.end_port}</h3>
                
                <div class="route-info ${riskClass}">
                    <h4>✅ Optimized Route</h4>
                    <p><strong>Path:</strong> ${data.optimized_route.name}</p>
                    <p><strong>Delay:</strong> ${data.optimized_route.estimated_delay}h</p>
                    <p><strong>Risk:</strong> ${data.optimized_route.risk_level.toUpperCase()}</p>
                    <p><strong>Distance:</strong> ${data.optimized_route.distance} km</p>
                </div>
                
                <div class="route-info risk-high">
                    <h4>🚫 Original Route</h4>
                    <p><strong>Path:</strong> ${data.original_route.name}</p>
                    <p><strong>Delay:</strong> ${data.original_route.estimated_delay}h</p>
                    <p><strong>Risk:</strong> ${data.original_route.risk_level.toUpperCase()}</p>
                </div>
                
                <div style="background: #e7f3ff; padding: 15px; border-radius: 5px; margin-top: 15px;">
                    <h4>🎯 Optimization Result</h4>
                    <p><strong>Time Saved:</strong> ${data.improvement.hours_saved} hours</p>
                    <p><strong>Improvement:</strong> ${data.improvement.percentage}%</p>
                    <p><strong>Risk Reduction:</strong> ${data.improvement.risk_reduction}</p>
                </div>
                
                <div style="margin-top: 15px;">
                    <h4>🌤️ Weather Conditions</h4>
                    ${data.weather_zones.map(zone => `
                        <div style="margin: 5px 0; padding: 5px; background: ${zone.color}20; border-radius: 3px;">
                            ${zone.symbol} ${zone.condition} (${zone.severity})
                        </div>
                    `).join('')}
                </div>
            `;
        }

        // Load default route
        showRoute('SIN', 'SHA');
    </script>
</body>
</html>
"""

# Port database with coordinates
PORTS = {
    'SIN': {'name': 'Singapore', 'lat': 1.3521, 'lon': 103.8198},
    'SHA': {'name': 'Shanghai', 'lat': 31.2304, 'lon': 121.4737},
    'RTM': {'name': 'Rotterdam', 'lat': 51.9244, 'lon': 4.4777},
    'DXB': {'name': 'Dubai', 'lat': 25.2769, 'lon': 55.2962},
    'LAX': {'name': 'Los Angeles', 'lat': 34.0522, 'lon': -118.2437},
    'JKT': {'name': 'Jakarta', 'lat': -6.2088, 'lon': 106.8456},
    'NYC': {'name': 'New York', 'lat': 40.7128, 'lon': -74.0060},
    'LON': {'name': 'London', 'lat': 51.5074, 'lon': -0.1278},
    'HKG': {'name': 'Hong Kong', 'lat': 22.3193, 'lon': 114.1694},
    'SYD': {'name': 'Sydney', 'lat': -33.8688, 'lon': 151.2093}
}

def calculate_great_circle(start_lat, start_lon, end_lat, end_lon, points=10):
    """Calculate great circle route coordinates"""
    coordinates = []
    
    for i in range(points + 1):
        fraction = i / points
        
        # Spherical interpolation
        lat = start_lat + (end_lat - start_lat) * fraction
        lon = start_lon + (end_lon - start_lon) * fraction
        
        # Add some curvature for great circle
        if abs(start_lon - end_lon) > 180:
            adjustment = math.sin(fraction * math.pi) * 10
            lat += adjustment
        
        coordinates.append([lat, lon])
    
    return coordinates

def calculate_detour_route(start_lat, start_lon, end_lat, end_lon, direction='north', points=10):
    """Calculate detour route to avoid bad weather"""
    coordinates = []
    mid_lat = (start_lat + end_lat) / 2
    mid_lon = (start_lon + end_lon) / 2
    
    # Add detour based on direction
    if direction == 'north':
        detour_lat = mid_lat + 15  # Go north
        detour_lon = mid_lon
    elif direction == 'south':
        detour_lat = mid_lat - 15  # Go south
        detour_lon = mid_lon
    else:  # coastal
        detour_lat = mid_lat
        detour_lon = mid_lon + 20  # Go east/coastal
    
    # Create curved route through detour point
    for i in range(points + 1):
        fraction = i / points
        
        if fraction < 0.5:
            # First half to detour point
            sub_fraction = fraction * 2
            lat = start_lat + (detour_lat - start_lat) * sub_fraction
            lon = start_lon + (detour_lon - start_lon) * sub_fraction
        else:
            # Second half from detour to end
            sub_fraction = (fraction - 0.5) * 2
            lat = detour_lat + (end_lat - detour_lat) * sub_fraction
            lon = detour_lon + (end_lon - detour_lon) * sub_fraction
        
        coordinates.append([lat, lon])
    
    return coordinates

def generate_weather_zones(start_lat, start_lon, end_lat, end_lon):
    """Generate simulated weather zones along the route"""
    zones = []
    
    # Storm in the middle of direct route
    zones.append({
        'position_percent': 40,
        'condition': 'Storm',
        'severity': 'High',
        'impact': 8.5,
        'symbol': '⛈️',
        'color': '#dc3545'
    })
    
    # Clear weather in northern route
    zones.append({
        'position_percent': 60,
        'condition': 'Clear',
        'severity': 'Low', 
        'impact': 0.5,
        'symbol': '☀️',
        'color': '#28a745'
    })
    
    # Moderate winds in southern route
    zones.append({
        'position_percent': 50,
        'condition': 'Strong Winds',
        'severity': 'Medium',
        'impact': 3.2,
        'symbol': '💨',
        'color': '#fd7e14'
    })
    
    return zones

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/route/<start_port>/<end_port>')
def get_route(start_port, end_port):
    """Get route data with coordinates for map visualization"""
    start_port = start_port.upper()
    end_port = end_port.upper()
    
    if start_port not in PORTS or end_port not in PORTS:
        return jsonify({'error': 'Port not found'}), 404
    
    start = PORTS[start_port]
    end = PORTS[end_port]
    
    # Calculate routes
    original_coords = calculate_great_circle(start['lat'], start['lon'], end['lat'], end['lon'])
    optimized_coords = calculate_detour_route(start['lat'], start['lon'], end['lat'], end['lon'], 'north')
    
    # Weather data
    weather_zones = generate_weather_zones(start['lat'], start['lon'], end['lat'], end['lon'])
    
    # Route information
    original_distance = calculate_route_distance(original_coords)
    optimized_distance = calculate_route_distance(optimized_coords)
    
    return jsonify({
        'start_port': start_port,
        'end_port': end_port,
        'ports': PORTS,
        'original_route': {
            'name': 'Direct Great Circle',
            'coordinates': original_coords,
            'estimated_delay': 12.5,
            'risk_level': 'high',
            'distance': round(original_distance)
        },
        'optimized_route': {
            'name': 'Northern Detour',
            'coordinates': optimized_coords,
            'estimated_delay': 4.2,
            'risk_level': 'low',
            'distance': round(optimized_distance)
        },
        'weather_zones': weather_zones,
        'improvement': {
            'hours_saved': 8.3,
            'percentage': 66.4,
            'risk_reduction': 'High → Low'
        }
    })

def calculate_route_distance(coordinates):
    """Calculate approximate distance of route in km"""
    total_distance = 0
    for i in range(len(coordinates) - 1):
        lat1, lon1 = coordinates[i]
        lat2, lon2 = coordinates[i + 1]
        distance = math.sqrt((lat2-lat1)**2 + (lon2-lon1)**2) * 111
        total_distance += distance
    return total_distance

@app.route('/api/ports')
def get_ports():
    return jsonify({'success': True, 'ports': PORTS})

if __name__ == '__main__':
    print("🚀 Supply Chain Oracle with Live Maps")
    print("📍 http://localhost:5000")
    print("🗺️ Features:")
    print("   - Interactive world map")
    print("   - Route visualization") 
    print("   - Weather zone display")
    print("   - Multiple port routes")
    print("   - Real-time optimization")
    app.run(debug=True, port=5000, host='0.0.0.0')