import folium
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime
import webbrowser
import os
from ..utils.logger import logger

class Dashboard:
    def __init__(self):
        self.map_templates = {
            'openstreetmap': 'OpenStreetMap',
            'cartodbpositron': 'CartoDB Positron',
            'cartodbdark_matter': 'CartoDB Dark Matter'
        }
        self.plots_dir = "data/visualization"
        os.makedirs(self.plots_dir, exist_ok=True)
    
    def create_route_map(self, predictions, route_coordinates, title="Shipment Route Analysis"):
        """Create an interactive map showing the route and predictions"""
        try:
            if not predictions or not route_coordinates:
                logger.error("No data available for map creation")
                return None
            
            # Create base map centered on route
            center_lat = np.mean([p[0] for p in route_coordinates])
            center_lon = np.mean([p[1] for p in route_coordinates])
            
            route_map = folium.Map(
                location=[center_lat, center_lon],
                zoom_start=4,
                tiles=self.map_templates['cartodbpositron']
            )
            
            # Add route line
            folium.PolyLine(
                route_coordinates,
                color='blue',
                weight=3,
                opacity=0.7,
                popup='Original Route',
                tooltip='Click for route info'
            ).add_to(route_map)
            
            # Add prediction points
            for pred in predictions:
                lat, lon = pred['latitude'], pred['longitude']
                delay = pred['predicted_delay_hours']
                risk = pred['risk_level']
                
                # Color based on risk level
                color_map = {
                    'low': 'green',
                    'medium': 'orange', 
                    'high': 'red',
                    'critical': 'darkred'
                }
                color = color_map.get(risk, 'gray')
                
                # Size based on delay
                size = max(5, min(delay * 2, 20))
                
                # Create popup content
                popup_content = f"""
                <b>Delay Prediction</b><br>
                <b>Location:</b> ({lat:.4f}, {lon:.4f})<br>
                <b>Predicted Delay:</b> {delay} hours<br>
                <b>Risk Level:</b> {risk}<br>
                <b>Confidence:</b> {pred.get('confidence_score', 0.5)*100:.1f}%<br>
                <b>Weather:</b> {pred.get('weather_conditions', {}).get('weather_condition', 'N/A')}
                """
                
                folium.CircleMarker(
                    location=[lat, lon],
                    radius=size,
                    color=color,
                    fill=True,
                    fillColor=color,
                    fillOpacity=0.7,
                    popup=folium.Popup(popup_content, max_width=300),
                    tooltip=f"Delay: {delay}h, Risk: {risk}"
                ).add_to(route_map)
            
            # Add legend
            legend_html = '''
            <div style="position: fixed; 
                        top: 10px; left: 50px; width: 200px; height: 150px; 
                        background-color: white; border:2px solid grey; z-index:9999; 
                        font-size:14px; padding: 10px">
            <b>Risk Legend</b><br>
            <i class="fa fa-circle" style="color:green"></i> Low Risk (0-2h)<br>
            <i class="fa fa-circle" style="color:orange"></i> Medium Risk (2-6h)<br>
            <i class="fa fa-circle" style="color:red"></i> High Risk (6-12h)<br>
            <i class="fa fa-circle" style="color:darkred"></i> Critical Risk (12h+)<br>
            </div>
            '''
            route_map.get_root().html.add_child(folium.Element(legend_html))
            
            # Save map
            map_path = os.path.join(self.plots_dir, f"route_map_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
            route_map.save(map_path)
            
            logger.info(f"Route map saved to {map_path}")
            return route_map, map_path
            
        except Exception as e:
            logger.error(f"Error creating route map: {e}")
            return None, None
    
    def create_delay_analysis_chart(self, predictions):
        """Create interactive charts for delay analysis"""
        try:
            if not predictions:
                logger.error("No predictions available for chart")
                return None
            
            df = pd.DataFrame(predictions)
            
            # Create subplots
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=(
                    'Delay Distribution Along Route',
                    'Risk Level Distribution', 
                    'Cumulative Delay Over Route',
                    'Weather Conditions vs Delay'
                ),
                specs=[
                    [{"type": "scatter"}, {"type": "pie"}],
                    [{"type": "scatter"}, {"type": "scatter"}]
                ]
            )
            
            # 1. Delay distribution along route
            fig.add_trace(
                go.Scatter(
                    x=df.index,
                    y=df['predicted_delay_hours'],
                    mode='lines+markers',
                    name='Predicted Delay',
                    line=dict(color='red', width=2),
                    marker=dict(size=8, color=df['predicted_delay_hours'], 
                              colorscale='RdYlGn_r', showscale=True)
                ),
                row=1, col=1
            )
            
            # 2. Risk level distribution
            risk_counts = df['risk_level'].value_counts()
            fig.add_trace(
                go.Pie(
                    labels=risk_counts.index,
                    values=risk_counts.values,
                    name='Risk Distribution',
                    hole=0.4,
                    marker_colors=['green', 'orange', 'red', 'darkred']
                ),
                row=1, col=2
            )
            
            # 3. Cumulative delay
            df_sorted = df.sort_values('point_id')
            cumulative_delay = df_sorted['predicted_delay_hours'].cumsum()
            fig.add_trace(
                go.Scatter(
                    x=df_sorted.index,
                    y=cumulative_delay,
                    mode='lines',
                    name='Cumulative Delay',
                    line=dict(color='blue', width=3)
                ),
                row=2, col=1
            )
            
            # 4. Weather vs Delay (if weather data available)
            if 'weather_conditions' in df.columns and not df.empty:
                wind_speeds = []
                for _, row in df.iterrows():
                    weather = row['weather_conditions']
                    if weather and 'wind_speed' in weather:
                        wind_speeds.append(weather['wind_speed'])
                    else:
                        wind_speeds.append(np.nan)
                
                if any(not np.isnan(ws) for ws in wind_speeds):
                    fig.add_trace(
                        go.Scatter(
                            x=wind_speeds,
                            y=df['predicted_delay_hours'],
                            mode='markers',
                            name='Wind Speed vs Delay',
                            marker=dict(
                                size=10,
                                color=df['predicted_delay_hours'],
                                colorscale='Viridis',
                                showscale=False
                            )
                        ),
                        row=2, col=2
                    )
            
            # Update layout
            fig.update_layout(
                title_text="Shipment Delay Analysis Dashboard",
                height=800,
                showlegend=True,
                template="plotly_white"
            )
            
            # Update axes labels
            fig.update_xaxes(title_text="Route Point", row=1, col=1)
            fig.update_yaxes(title_text="Delay (hours)", row=1, col=1)
            fig.update_xaxes(title_text="Route Point", row=2, col=1)
            fig.update_yaxes(title_text="Cumulative Delay (hours)", row=2, col=1)
            fig.update_xaxes(title_text="Wind Speed (m/s)", row=2, col=2)
            fig.update_yaxes(title_text="Delay (hours)", row=2, col=2)
            
            # Save chart
            chart_path = os.path.join(self.plots_dir, f"delay_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
            fig.write_html(chart_path)
            
            logger.info(f"Delay analysis chart saved to {chart_path}")
            return fig, chart_path
            
        except Exception as e:
            logger.error(f"Error creating delay analysis chart: {e}")
            return None, None
    
    def create_risk_heatmap(self, predictions, route_coordinates):
        """Create a heatmap of risk along the route"""
        try:
            if not predictions:
                logger.error("No predictions for heatmap")
                return None
            
            # Create risk values for coordinates
            lats = [p['latitude'] for p in predictions]
            lons = [p['longitude'] for p in predictions]
            
            risk_values = []
            for pred in predictions:
                risk_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
                risk_values.append(risk_map.get(pred['risk_level'], 0))
            
            # Create heatmap
            fig = go.Figure(go.Densitymapbox(
                lat=lats,
                lon=lons,
                z=risk_values,
                radius=20,
                colorscale=['green', 'yellow', 'orange', 'red', 'darkred'],
                zmin=1,
                zmax=4,
                colorbar=dict(
                    title="Risk Level",
                    titleside="right",
                    tickmode="array",
                    tickvals=[1, 2, 3, 4],
                    ticktext=["Low", "Medium", "High", "Critical"]
                )
            ))
            
            # Add route line
            route_lats = [p[0] for p in route_coordinates]
            route_lons = [p[1] for p in route_coordinates]
            
            fig.add_trace(go.Scattermapbox(
                lat=route_lats,
                lon=route_lons,
                mode='lines',
                line=dict(width=3, color='blue'),
                name='Shipping Route'
            ))
            
            # Update layout
            center_lat = np.mean(route_lats)
            center_lon = np.mean(route_lons)
            
            fig.update_layout(
                title="Shipping Route Risk Heatmap",
                mapbox=dict(
                    style="openstreetmap",
                    center=dict(lat=center_lat, lon=center_lon),
                    zoom=3
                ),
                height=600,
                margin={"r":0,"t":30,"l":0,"b":0}
            )
            
            # Save heatmap
            heatmap_path = os.path.join(self.plots_dir, f"risk_heatmap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
            fig.write_html(heatmap_path)
            
            logger.info(f"Risk heatmap saved to {heatmap_path}")
            return fig, heatmap_path
            
        except Exception as e:
            logger.error(f"Error creating risk heatmap: {e}")
            return None, None
    
    def create_summary_dashboard(self, route_summary, predictions):
        """Create a comprehensive summary dashboard"""
        try:
            # Create summary cards
            summary_fig = go.Figure()
            
            # Add summary as annotation
            summary_text = f"""
            <b>Route Summary</b><br>
            Total Predicted Delay: {route_summary['total_predicted_delay']} hours<br>
            Max Risk Level: {route_summary['max_risk_level']}<br>
            Route Viability: {route_summary['route_viability']}<br>
            Critical Points: {route_summary['critical_points']}<br>
            Average Confidence: {route_summary['average_confidence']*100:.1f}%<br>
            Additional Days: {route_summary['estimated_additional_days']}
            """
            
            summary_fig.add_annotation(
                text=summary_text,
                align='left',
                x=0.5, y=0.5,
                xref="paper", yref="paper",
                showarrow=False,
                font=dict(size=14),
                bordercolor="black",
                borderwidth=1,
                borderpad=10,
                bgcolor="lightblue"
            )
            
            summary_fig.update_layout(
                title="Route Summary Dashboard",
                xaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
                yaxis=dict(showticklabels=False, showgrid=False, zeroline=False),
                height=300,
                margin={"r":0,"t":50,"l":0,"b":0}
            )
            
            # Save summary
            summary_path = os.path.join(self.plots_dir, f"summary_dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
            summary_fig.write_html(summary_path)
            
            logger.info(f"Summary dashboard saved to {summary_path}")
            return summary_fig, summary_path
            
        except Exception as e:
            logger.error(f"Error creating summary dashboard: {e}")
            return None, None
    
    def display_multiple_routes(self, route_results):
        """Display comparison of multiple routes"""
        try:
            if not route_results:
                logger.error("No route results for comparison")
                return None
            
            # Create comparison chart
            routes = []
            total_delays = []
            risk_levels = []
            viabilities = []
            
            for result in route_results:
                route_info = result['route_info']
                summary = result['route_summary']
                
                routes.append(f"{route_info['start_port']}→{route_info['end_port']}")
                total_delays.append(summary['total_predicted_delay'])
                risk_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
                risk_levels.append(risk_map.get(summary['max_risk_level'], 0))
                viability_map = {'low': 1, 'medium': 2, 'high': 3}
                viabilities.append(viability_map.get(summary['route_viability'], 0))
            
            # Create comparison figure
            fig = make_subplots(
                rows=1, cols=3,
                subplot_titles=('Total Delay (hours)', 'Max Risk Level', 'Route Viability'),
                specs=[[{"type": "bar"}, {"type": "bar"}, {"type": "bar"}]]
            )
            
            # Total delays
            fig.add_trace(
                go.Bar(x=routes, y=total_delays, name='Total Delay', 
                      marker_color='red'),
                row=1, col=1
            )
            
            # Risk levels
            fig.add_trace(
                go.Bar(x=routes, y=risk_levels, name='Risk Level',
                      marker_color='orange'),
                row=1, col=2
            )
            
            # Viability
            fig.add_trace(
                go.Bar(x=routes, y=viabilities, name='Viability',
                      marker_color='green'),
                row=1, col=3
            )
            
            fig.update_layout(
                title_text="Multiple Route Comparison",
                height=500,
                showlegend=False,
                template="plotly_white"
            )
            
            # Update y-axes for risk and viability
            fig.update_yaxes(tickvals=[1, 2, 3, 4], 
                           ticktext=["Low", "Medium", "High", "Critical"],
                           row=1, col=2)
            fig.update_yaxes(tickvals=[1, 2, 3],
                           ticktext=["Low", "Medium", "High"],
                           row=1, col=3)
            
            # Save comparison
            comparison_path = os.path.join(self.plots_dir, f"route_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
            fig.write_html(comparison_path)
            
            logger.info(f"Route comparison saved to {comparison_path}")
            
            # Open in browser
            webbrowser.open(f'file://{os.path.abspath(comparison_path)}')
            
            return fig, comparison_path
            
        except Exception as e:
            logger.error(f"Error displaying multiple routes: {e}")
            return None, None
    
    def open_dashboard(self, file_path):
        """Open dashboard in web browser"""
        try:
            webbrowser.open(f'file://{os.path.abspath(file_path)}')
            logger.info(f"Dashboard opened: {file_path}")
        except Exception as e:
            logger.error(f"Error opening dashboard: {e}")