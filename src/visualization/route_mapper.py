import folium
from folium.plugins import HeatMap, MarkerCluster
import plotly.graph_objects as go
import numpy as np
import os
from datetime import datetime
from ..utils.logger import logger

class RouteMapper:
    def __init__(self):
        self.map_styles = {
            'light': 'CartoDB positron',
            'dark': 'CartoDB dark_matter',
            'satellite': 'OpenStreetMap'
        }
    
    def create_interactive_route_map(self, route_data, predictions=None, alternative_routes=None):
        """Create an interactive map with routes and predictions"""
        try:
            if not route_data:
                logger.error("No route data provided")
                return None
            
            # Calculate map center
            lats = [point[0] for point in route_data]
            lons = [point[1] for point in route_data]
            center_lat = np.mean(lats)
            center_lon = np.mean(lons)
            
            # Create base map
            m = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=4,
                tiles=self.map_styles['light']
            )
            
            # Add main route
            self._add_route_to_map(m, route_data, 'Main Route', 'blue')
            
            # Add predictions if available
            if predictions:
                self._add_predictions_to_map(m, predictions)
            
            # Add alternative routes if available
            if alternative_routes:
                self._add_alternative_routes(m, alternative_routes)
            
            # Add layer control
            folium.LayerControl().add_to(m)
            
            # Add legend
            self._add_legend(m)
            
            return m
            
        except Exception as e:
            logger.error(f"Error creating interactive route map: {e}")
            return None
    
    def _add_route_to_map(self, map_obj, route_coords, route_name, color):
        """Add a route to the map"""
        try:
            folium.PolyLine(
                route_coords,
                popup=folium.Popup(f"<b>{route_name}</b>", max_width=300),
                tooltip=route_name,
                color=color,
                weight=4,
                opacity=0.8
            ).add_to(map_obj)
            
        except Exception as e:
            logger.error(f"Error adding route to map: {e}")
    
    def _add_predictions_to_map(self, map_obj, predictions):
        """Add prediction markers to map"""
        try:
            # Create feature groups for different risk levels
            risk_groups = {
                'low': folium.FeatureGroup(name='Low Risk'),
                'medium': folium.FeatureGroup(name='Medium Risk'),
                'high': folium.FeatureGroup(name='High Risk'),
                'critical': folium.FeatureGroup(name='Critical Risk')
            }
            
            for pred in predictions:
                lat, lon = pred['latitude'], pred['longitude']
                risk = pred['risk_level']
                delay = pred['predicted_delay_hours']
                
                # Determine color and icon
                color_map = {
                    'low': 'green',
                    'medium': 'orange',
                    'high': 'red',
                    'critical': 'darkred'
                }
                color = color_map.get(risk, 'gray')
                
                # Create popup content
                popup_content = f"""
                <div style="width: 250px;">
                    <h4>Delay Prediction</h4>
                    <b>Risk Level:</b> {risk.upper()}<br>
                    <b>Predicted Delay:</b> {delay} hours<br>
                    <b>Confidence:</b> {pred.get('confidence_score', 0.5)*100:.1f}%<br>
                    <hr>
                    <b>Weather Conditions:</b><br>
                    {self._format_weather_info(pred.get('weather_conditions', {}))}
                </div>
                """
                
                # Create marker
                folium.CircleMarker(
                    location=[lat, lon],
                    radius=8 + (delay / 2),  # Size based on delay
                    popup=folium.Popup(popup_content, max_width=300),
                    tooltip=f"Delay: {delay}h | Risk: {risk}",
                    color=color,
                    fillColor=color,
                    fillOpacity=0.7,
                    weight=2
                ).add_to(risk_groups[risk])
            
            # Add all feature groups to map
            for group in risk_groups.values():
                group.add_to(map_obj)
                
        except Exception as e:
            logger.error(f"Error adding predictions to map: {e}")
    
    def _add_alternative_routes(self, map_obj, alternative_routes):
        """Add alternative routes to map"""
        try:
            alt_group = folium.FeatureGroup(name='Alternative Routes')
            
            colors = ['purple', 'darkblue', 'darkgreen', 'darkpurple']
            
            for i, alt_route in enumerate(alternative_routes):
                if i >= len(colors):
                    break
                    
                route_coords = alt_route['route']
                route_name = alt_route.get('type', f'Alternative {i+1}')
                
                folium.PolyLine(
                    route_coords,
                    popup=folium.Popup(
                        f"<b>{route_name}</b><br>"
                        f"Distance: {alt_route.get('distance', 0):.0f} nm<br>"
                        f"Weather Risk: {alt_route.get('weather_risk', 0):.2f}",
                        max_width=300
                    ),
                    tooltip=route_name,
                    color=colors[i],
                    weight=3,
                    opacity=0.6,
                    dash_array='5, 5'  # Dashed line for alternatives
                ).add_to(alt_group)
            
            alt_group.add_to(map_obj)
            
        except Exception as e:
            logger.error(f"Error adding alternative routes: {e}")
    
    def _format_weather_info(self, weather_data):
        """Format weather information for popup"""
        if not weather_data:
            return "No weather data"
        
        try:
            info_parts = []
            if 'wind_speed' in weather_data:
                info_parts.append(f"Wind: {weather_data['wind_speed']} m/s")
            if 'wave_height' in weather_data:
                info_parts.append(f"Waves: {weather_data['wave_height']} m")
            if 'visibility' in weather_data:
                info_parts.append(f"Visibility: {weather_data['visibility']} km")
            if 'weather_condition' in weather_data:
                info_parts.append(f"Weather: {weather_data['weather_condition']}")
            
            return "<br>".join(info_parts) if info_parts else "Basic weather data"
            
        except Exception as e:
            logger.error(f"Error formatting weather info: {e}")
            return "Weather data available"
    
    def _add_legend(self, map_obj):
        """Add legend to the map"""
        try:
            legend_html = '''
            <div style="position: fixed; 
                        top: 10px; left: 50px; width: 220px; height: 180px; 
                        background-color: white; border:2px solid grey; z-index:9999; 
                        font-size:12px; padding: 10px; border-radius: 5px;">
            <h4 style="margin-top:0;">Map Legend</h4>
            <div style="background-color: blue; height: 3px; margin: 5px 0;"></div>
            <span>Main Route</span><br>
            <div style="background-color: purple; height: 3px; margin: 5px 0; border-dashed: 5px;"></div>
            <span>Alternative Routes</span><br>
            <div style="display: flex; align-items: center; margin: 2px 0;">
                <div style="width: 12px; height: 12px; border-radius: 50%; background-color: green; margin-right: 5px;"></div>
                <span>Low Risk (0-2h)</span>
            </div>
            <div style="display: flex; align-items: center; margin: 2px 0;">
                <div style="width: 12px; height: 12px; border-radius: 50%; background-color: orange; margin-right: 5px;"></div>
                <span>Medium Risk (2-6h)</span>
            </div>
            <div style="display: flex; align-items: center; margin: 2px 0;">
                <div style="width: 12px; height: 12px; border-radius: 50%; background-color: red; margin-right: 5px;"></div>
                <span>High Risk (6-12h)</span>
            </div>
            <div style="display: flex; align-items: center; margin: 2px 0;">
                <div style="width: 12px; height: 12px; border-radius: 50%; background-color: darkred; margin-right: 5px;"></div>
                <span>Critical Risk (12h+)</span>
            </div>
            </div>
            '''
            map_obj.get_root().html.add_child(folium.Element(legend_html))
            
        except Exception as e:
            logger.error(f"Error adding legend: {e}")
    
    def save_map(self, map_obj, filename=None):
        """Save map to HTML file"""
        try:
            if filename is None:
                filename = f"route_map_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            
            filepath = os.path.join('data/visualization', filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            map_obj.save(filepath)
            logger.info(f"Map saved to {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error saving map: {e}")
            return None
    
    def create_elevation_profile(self, route_coordinates, predictions=None):
        """Create an elevation-like profile for the route (simulated)"""
        try:
            # Simulate elevation-like data (in reality, this would use actual elevation)
            distances = [i * 100 for i in range(len(route_coordinates))]  # km
            # Simulated "difficulty" profile based on latitude variation
            elevations = [abs(coord[0]) * 1000 for coord in route_coordinates]
            
            fig = go.Figure()
            
            # Add base elevation line
            fig.add_trace(go.Scatter(
                x=distances,
                y=elevations,
                mode='lines',
                name='Route Profile',
                line=dict(color='blue', width=2),
                fill='tozeroy',
                fillcolor='rgba(0,0,255,0.1)'
            ))
            
            # Add prediction markers if available
            if predictions:
                risk_colors = {
                    'low': 'green',
                    'medium': 'orange',
                    'high': 'red',
                    'critical': 'darkred'
                }
                
                for i, pred in enumerate(predictions):
                    if i < len(distances):
                        fig.add_trace(go.Scatter(
                            x=[distances[i]],
                            y=[elevations[i]],
                            mode='markers',
                            name=f'Point {i}',
                            marker=dict(
                                size=12,
                                color=risk_colors.get(pred['risk_level'], 'gray'),
                                symbol='circle',
                                line=dict(width=2, color='white')
                            ),
                            text=f"Delay: {pred['predicted_delay_hours']}h<br>Risk: {pred['risk_level']}",
                            hoverinfo='text'
                        ))
            
            fig.update_layout(
                title='Route Difficulty Profile',
                xaxis_title='Distance (km)',
                yaxis_title='Route Difficulty',
                height=400,
                template="plotly_white"
            )
            
            return fig
            
        except Exception as e:
            logger.error(f"Error creating elevation profile: {e}")
            return None