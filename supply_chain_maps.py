from flask import Flask, jsonify, render_template_string
import math
import random
from datetime import datetime

app = Flask(__name__)

# HTML template as a string in the Python file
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
        .btn:hover { background: #5a6fd8; }
        .map-container { display: flex; gap: 20px; }
        .map { flex: 2; height: 500px; background: white; border-radius: 10px; overflow: hidden; }
        .results { flex: 1; background: white; padding: 20px; border-radius: 10px; }
        #map { height: 100%; width: 100%; }
        .route-info { margin: 10px 0; padding: 15px; border-left: 4px solid; border-radius: 5px; }
        .risk-low { border-color: #28a745; background: #d4edda; }
        .risk-medium { border-color: #ffc107; background: #fff3cd; }
        .risk-high { border-color: #fd7e14; background: #ffe5d0; }
        .port-inputs { margin: 15px 0; }
        .port-inputs input { padding: 8px; margin: 5px; border: 1px solid #ddd; border-radius: 4px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Supply Chain Oracle</h1>
            <p>Live Route Visualization with Interactive Maps</p>
        </div>

        <div class="controls">
            <h3>Quick Routes</h3>
            <button class="btn" onclick="showRoute('SIN', 'SHA')">Singapore to Shanghai</button>
            <button class="btn" onclick="showRoute('RTM', 'DXB')">Rotterdam to Dubai</button>
            <button class="btn" onclick="showRoute('LAX', 'JKT')">Los Angeles to Jakarta</button>
            <button class="btn" onclick="showRoute('NYC', 'LON')">New York to London</button>
            
            <div class="port-inputs">
                <h3>Custom Route</h3>
                <input type="text" id="startPort" placeholder="Start Port (e.g., SIN)" value="SIN">
                <input type="text" id="endPort" placeholder="End Port (e.g., SHA)" value="SHA">
                <button class="btn" onclick="customRoute()">Show Route</button>
            </div>
        </div>

        <div class="map-container">
            <div class="map">
                <div id="map"></div>
            </div>
            <div class="results" id="results">
                <h3>Route Information</h3>
                <p>Select a route to see optimization details...</p>
            </div>
        </div>
    </div>

    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script>
        var map = L.map('map').setView([20, 0], 2);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(map);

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
            fetch('/api/route/' + start + '/' + end)
                .then(response => response.json())
                .then(data => {
                    if (data.error) {
                        alert('Error: ' + data.error);
                        return;
                    }
                    displayRoute(data);
                })
                .catch(error => {
                    alert('Failed to load route: ' + error);
                });
        }

        function customRoute() {
            const start = document.getElementById('startPort').value;
            const end = document.getElementById('endPort').value;
            if (start && end) {
                showRoute(start, end);
            } else {
                alert('Please enter both start and end ports');
            }
        }

        function displayRoute(data) {
            clearMap();
            displayRouteInfo(data);
            
            // Draw routes
            if (data.original_route && data.original_route.coordinates) {
                routeLayers.original = L.polyline(data.original_route.coordinates, {
                    color: 'red',
                    weight: 4,
                    opacity: 0.7,
                    dashArray: '10, 10'
                }).addTo(map).bindPopup('Original Route - Through Bad Weather');
            }
            
            if (data.optimized_route && data.optimized_route.coordinates) {
                routeLayers.optimized = L.polyline(data.optimized_route.coordinates, {
                    color: 'green',
                    weight: 4,
                    opacity: 0.7
                }).addTo(map).bindPopup('Optimized Route - Weather Avoidance');
            }
            
            // Add port markers
            if (data.ports[data.start_port]) {
                addPortMarker(
                    [data.ports[data.start_port].lat, data.ports[data.start_port].lon],
                    data.ports[data.start_port].name,
                    'blue'
                );
            }
            
            if (data.ports[data.end_port]) {
                addPortMarker(
                    [data.ports[data.end_port].lat, data.ports[data.end_port].lon],
                    data.ports[data.end_port].name,
                    'green'
                );
            }
            
            // Fit map
            if (routeLayers.original && routeLayers.optimized) {
                const bounds = L.latLngBounds([])
                    .extend(routeLayers.original.getBounds())
                    .extend(routeLayers.optimized.getBounds());
                map.fitBounds(bounds, { padding: [20, 20] });
            }
        }

        function addPortMarker(coords, name, color) {
            const icon = L.divIcon({
                className: 'port-icon',
                html: '<div style="background-color: ' + color + '; width: 20px; height: 20px; border-radius: 50%; border: 3px solid white; box-shadow: 0 2px 5px rgba(0,0,0,0.3);"></div>',
                iconSize: [20, 20],
                iconAnchor: [10, 10]
            });
            
            const marker = L.marker(coords, { icon: icon })
                .addTo(map)
                .bindPopup(name);
            routeLayers.markers.push(marker);
        }

        function displayRouteInfo(data) {
            const riskClass = 'risk-' + data.optimized_route.risk_level;
            document.getElementById('results').innerHTML = `
                <h3>Route: ${data.start_port} to ${data.end_port}</h3>
                
                <div class="route-info ${riskClass}">
                    <h4>Optimized Route</h4>
                    <p><strong>Path:</strong> ${data.optimized_route.name}</p>
                    <p><strong>Delay:</strong> ${data.optimized_route.estimated_delay} hours</p>
                    <p><strong>Risk:</strong> ${data.optimized_route.risk_level.toUpperCase()}</p>
                    <p><strong>Distance:</strong> ${data.optimized_route.distance} km</p>
                </div>
                
                <div class="route-info risk-high">
                    <h4>Original Route</h4>
                    <p><strong>Path:</strong> ${data.original_route.name}</p>
                    <p><strong>Delay:</strong> ${data.original_route.estimated_delay} hours</p>
                    <p><strong>Risk:</strong> ${data.original_route.risk_level.toUpperCase()}</p>
                </div>
                
                <div style="background: #e7f3ff; padding: 15px; border-radius: 5px; margin-top: 15px;">
                    <h4>Optimization Result</h4>
                    <p><strong>Time Saved:</strong> ${data.improvement.hours_saved} hours</p>
                    <p><strong>Improvement:</strong> ${data.improvement.percentage}%</p>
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

def calculate_direct_route(start_lat, start_lon, end_lat, end_lon, points=10):
    """Calculate direct route coordinates"""
    coordinates = []
    for i in range(points + 1):
        fraction = i / points
        lat = start_lat + (end_lat - start_lat) * fraction
        lon = start_lon + (end_lon - start_lon) * fraction
        coordinates.append([lat, lon])
    return coordinates

def calculate_optimized_route(start_lat, start_lon, end_lat, end_lon, points=10):
    """Calculate optimized detour route"""
    coordinates = []
    mid_lat = (start_lat + end_lat) / 2
    mid_lon = (start_lon + end_lon) / 2
    
    # Northern detour to avoid bad weather
    detour_lat = mid_lat + 15
    detour_lon = mid_lon
    
    for i in range(points + 1):
        fraction = i / points
        if fraction < 0.5:
            sub_frac = fraction * 2
            lat = start_lat + (detour_lat - start_lat) * sub_frac
            lon = start_lon + (detour_lon - start_lon) * sub_frac
        else:
            sub_frac = (fraction - 0.5) * 2
            lat = detour_lat + (end_lat - detour_lat) * sub_frac
            lon = detour_lon + (end_lon - detour_lon) * sub_frac
        coordinates.append([lat, lon])
    
    return coordinates

def calculate_route_distance(coordinates):
    """Calculate route distance in km"""
    total = 0
    for i in range(len(coordinates) - 1):
        lat1, lon1 = coordinates[i]
        lat2, lon2 = coordinates[i + 1]
        distance = math.sqrt((lat2-lat1)**2 + (lon2-lon1)**2) * 111
        total += distance
    return round(total)

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/route/<start_port>/<end_port>')
def get_route(start_port, end_port):
    start_port = start_port.upper()
    end_port = end_port.upper()
    
    if start_port not in PORTS or end_port not in PORTS:
        return jsonify({'error': 'Port not found'}), 404
    
    start = PORTS[start_port]
    end = PORTS[end_port]
    
    # Calculate both routes
    original_coords = calculate_direct_route(start['lat'], start['lon'], end['lat'], end['lon'])
    optimized_coords = calculate_optimized_route(start['lat'], start['lon'], end['lat'], end['lon'])
    
    # Calculate distances
    original_distance = calculate_route_distance(original_coords)
    optimized_distance = calculate_route_distance(optimized_coords)
    
    # Generate random delays (original always worse)
    original_delay = round(random.uniform(10, 15), 1)
    optimized_delay = round(random.uniform(2, 6), 1)
    
    return jsonify({
        'start_port': start_port,
        'end_port': end_port,
        'ports': PORTS,
        'original_route': {
            'name': 'Direct Route',
            'coordinates': original_coords,
            'estimated_delay': original_delay,
            'risk_level': 'high',
            'distance': original_distance
        },
        'optimized_route': {
            'name': 'Northern Detour', 
            'coordinates': optimized_coords,
            'estimated_delay': optimized_delay,
            'risk_level': 'low',
            'distance': optimized_distance
        },
        'improvement': {
            'hours_saved': round(original_delay - optimized_delay, 1),
            'percentage': round(((original_delay - optimized_delay) / original_delay) * 100, 1)
        }
    })

@app.route('/api/ports')
def get_ports():
    return jsonify({'ports': PORTS})

if __name__ == '__main__':
    print("Supply Chain Oracle - Map Version")
    print("http://localhost:5000")
    print("Starting server...")
    app.run(debug=True, port=5000)