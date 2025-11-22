import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import os
from ..utils.logger import logger

class Analytics:
    def __init__(self):
        self.analytics_dir = "data/analytics"
        os.makedirs(self.analytics_dir, exist_ok=True)
    
    def analyze_prediction_patterns(self, predictions_history):
        """Analyze patterns in prediction history"""
        try:
            if not predictions_history:
                logger.warning("No prediction history for analysis")
                return None
            
            df = pd.DataFrame(predictions_history)
            
            # Convert timestamp if needed
            if 'timestamp' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df['date'] = df['timestamp'].dt.date
                df['hour'] = df['timestamp'].dt.hour
                df['day_of_week'] = df['timestamp'].dt.dayofweek
            
            analysis_results = {}
            
            # Time-based analysis
            if 'timestamp' in df.columns:
                analysis_results['time_analysis'] = self._analyze_time_patterns(df)
            
            # Risk distribution analysis
            if 'risk_level' in df.columns:
                analysis_results['risk_analysis'] = self._analyze_risk_distribution(df)
            
            # Delay pattern analysis
            if 'predicted_delay_hours' in df.columns:
                analysis_results['delay_analysis'] = self._analyze_delay_patterns(df)
            
            # Weather impact analysis
            if 'weather_conditions' in df.columns:
                analysis_results['weather_impact'] = self._analyze_weather_impact(df)
            
            logger.info("Prediction patterns analysis completed")
            return analysis_results
            
        except Exception as e:
            logger.error(f"Error analyzing prediction patterns: {e}")
            return None
    
    def _analyze_time_patterns(self, df):
        """Analyze time-based patterns in predictions"""
        try:
            time_analysis = {}
            
            # Daily patterns
            daily_delays = df.groupby('date')['predicted_delay_hours'].mean()
            time_analysis['daily_trend'] = {
                'mean_delay': float(daily_delays.mean()),
                'std_delay': float(daily_delays.std()),
                'trend': 'increasing' if len(daily_delays) > 1 and daily_delays.iloc[-1] > daily_delays.iloc[0] else 'decreasing'
            }
            
            # Hourly patterns
            hourly_delays = df.groupby('hour')['predicted_delay_hours'].mean()
            time_analysis['peak_hours'] = {
                'highest_delay_hour': int(hourly_delays.idxmax()),
                'lowest_delay_hour': int(hourly_delays.idxmin()),
                'peak_delay': float(hourly_delays.max())
            }
            
            # Weekly patterns
            if 'day_of_week' in df.columns:
                weekly_delays = df.groupby('day_of_week')['predicted_delay_hours'].mean()
                time_analysis['weekly_pattern'] = {
                    'worst_day': int(weekly_delays.idxmax()),
                    'best_day': int(weekly_delays.idxmin())
                }
            
            return time_analysis
            
        except Exception as e:
            logger.error(f"Error in time pattern analysis: {e}")
            return {}
    
    def _analyze_risk_distribution(self, df):
        """Analyze risk level distribution"""
        try:
            risk_counts = df['risk_level'].value_counts()
            total_predictions = len(df)
            
            risk_analysis = {
                'distribution': risk_counts.to_dict(),
                'percentages': (risk_counts / total_predictions * 100).round(2).to_dict(),
                'dominant_risk': risk_counts.idxmax(),
                'high_risk_percentage': (risk_counts.get('high', 0) + risk_counts.get('critical', 0)) / total_predictions * 100
            }
            
            return risk_analysis
            
        except Exception as e:
            logger.error(f"Error in risk distribution analysis: {e}")
            return {}
    
    def _analyze_delay_patterns(self, df):
        """Analyze delay patterns and statistics"""
        try:
            delays = df['predicted_delay_hours']
            
            delay_analysis = {
                'statistics': {
                    'mean': float(delays.mean()),
                    'median': float(delays.median()),
                    'std': float(delays.std()),
                    'min': float(delays.min()),
                    'max': float(delays.max()),
                    'q25': float(delays.quantile(0.25)),
                    'q75': float(delays.quantile(0.75))
                },
                'categories': {
                    'no_delay': len(delays[delays == 0]),
                    'minor_delay': len(delays[(delays > 0) & (delays <= 2)]),
                    'moderate_delay': len(delays[(delays > 2) & (delays <= 6)]),
                    'significant_delay': len(delays[(delays > 6) & (delays <= 12)]),
                    'major_delay': len(delays[delays > 12])
                }
            }
            
            return delay_analysis
            
        except Exception as e:
            logger.error(f"Error in delay pattern analysis: {e}")
            return {}
    
    def _analyze_weather_impact(self, df):
        """Analyze impact of weather conditions on delays"""
        try:
            # Extract weather features
            weather_features = []
            for _, row in df.iterrows():
                weather = row.get('weather_conditions', {})
                features = {
                    'wind_speed': weather.get('wind_speed', 0),
                    'wave_height': weather.get('wave_height', 0),
                    'visibility': weather.get('visibility', 10),
                    'delay': row['predicted_delay_hours']
                }
                weather_features.append(features)
            
            weather_df = pd.DataFrame(weather_features)
            
            # Calculate correlations
            correlations = weather_df.corr()['delay'].drop('delay')
            
            weather_impact = {
                'correlations': correlations.to_dict(),
                'most_influential': correlations.abs().idxmax(),
                'strongest_correlation': float(correlations.abs().max())
            }
            
            return weather_impact
            
        except Exception as e:
            logger.error(f"Error in weather impact analysis: {e}")
            return {}
    
    def create_analytics_dashboard(self, analysis_results, predictions_history):
        """Create comprehensive analytics dashboard"""
        try:
            if not analysis_results:
                logger.error("No analysis results for dashboard")
                return None
            
            df = pd.DataFrame(predictions_history)
            
            # Create subplots
            fig = make_subplots(
                rows=2, cols=3,
                subplot_titles=(
                    'Delay Distribution Over Time',
                    'Risk Level Distribution',
                    'Weather Impact Correlation',
                    'Delay Severity Categories',
                    'Hourly Delay Patterns',
                    'Delay Statistics'
                ),
                specs=[
                    [{"type": "scatter"}, {"type": "pie"}, {"type": "bar"}],
                    [{"type": "bar"}, {"type": "scatter"}, {"type": "box"}]
                ]
            )
            
            # 1. Delay distribution over time
            if 'timestamp' in df.columns:
                df_sorted = df.sort_values('timestamp')
                fig.add_trace(
                    go.Scatter(
                        x=df_sorted['timestamp'],
                        y=df_sorted['predicted_delay_hours'],
                        mode='lines+markers',
                        name='Delays Over Time',
                        line=dict(color='blue', width=1),
                        marker=dict(size=4, color='red')
                    ),
                    row=1, col=1
                )
            
            # 2. Risk level distribution
            if 'risk_level' in df.columns:
                risk_counts = df['risk_level'].value_counts()
                fig.add_trace(
                    go.Pie(
                        labels=risk_counts.index,
                        values=risk_counts.values,
                        name='Risk Distribution',
                        hole=0.3
                    ),
                    row=1, col=2
                )
            
            # 3. Weather impact correlation
            weather_impact = analysis_results.get('weather_impact', {})
            correlations = weather_impact.get('correlations', {})
            if correlations:
                fig.add_trace(
                    go.Bar(
                        x=list(correlations.keys()),
                        y=list(correlations.values()),
                        name='Weather Correlation',
                        marker_color='green'
                    ),
                    row=1, col=3
                )
            
            # 4. Delay severity categories
            delay_analysis = analysis_results.get('delay_analysis', {})
            categories = delay_analysis.get('categories', {})
            if categories:
                fig.add_trace(
                    go.Bar(
                        x=list(categories.keys()),
                        y=list(categories.values()),
                        name='Delay Categories',
                        marker_color='orange'
                    ),
                    row=2, col=1
                )
            
            # 5. Hourly delay patterns
            if 'hour' in df.columns:
                hourly_avg = df.groupby('hour')['predicted_delay_hours'].mean()
                fig.add_trace(
                    go.Scatter(
                        x=hourly_avg.index,
                        y=hourly_avg.values,
                        mode='lines+markers',
                        name='Hourly Pattern',
                        line=dict(color='purple', width=3)
                    ),
                    row=2, col=2
                )
            
            # 6. Delay statistics (box plot)
            if 'predicted_delay_hours' in df.columns:
                fig.add_trace(
                    go.Box(
                        y=df['predicted_delay_hours'],
                        name='Delay Distribution',
                        boxpoints='outliers',
                        marker_color='lightblue'
                    ),
                    row=2, col=3
                )
            
            # Update layout
            fig.update_layout(
                title_text="Supply Chain Analytics Dashboard",
                height=800,
                showlegend=True,
                template="plotly_white"
            )
            
            # Save dashboard
            dashboard_path = os.path.join(self.analytics_dir, f"analytics_dashboard_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
            fig.write_html(dashboard_path)
            
            logger.info(f"Analytics dashboard saved to {dashboard_path}")
            return fig, dashboard_path
            
        except Exception as e:
            logger.error(f"Error creating analytics dashboard: {e}")
            return None, None
    
    def generate_performance_report(self, analysis_results, model_performance):
        """Generate comprehensive performance report"""
        try:
            report = {
                'timestamp': datetime.now().isoformat(),
                'analysis_summary': analysis_results,
                'model_performance': model_performance,
                'key_insights': self._extract_key_insights(analysis_results, model_performance)
            }
            
            # Save report
            report_path = os.path.join(self.analytics_dir, f"performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
            
            import json
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"Performance report saved to {report_path}")
            return report, report_path
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {}, None
    
    def _extract_key_insights(self, analysis_results, model_performance):
        """Extract key insights from analysis results"""
        try:
            insights = []
            
            # Risk insights
            risk_analysis = analysis_results.get('risk_analysis', {})
            high_risk_pct = risk_analysis.get('high_risk_percentage', 0)
            if high_risk_pct > 20:
                insights.append(f"High alert: {high_risk_pct:.1f}% of predictions show high/critical risk")
            elif high_risk_pct < 5:
                insights.append(f"Good performance: Only {high_risk_pct:.1f}% high-risk predictions")
            
            # Delay insights
            delay_analysis = analysis_results.get('delay_analysis', {})
            delay_stats = delay_analysis.get('statistics', {})
            avg_delay = delay_stats.get('mean', 0)
            if avg_delay > 8:
                insights.append(f"Significant delays: Average delay of {avg_delay:.1f} hours")
            elif avg_delay < 2:
                insights.append(f"Minimal delays: Average delay of {avg_delay:.1f} hours")
            
            # Weather insights
            weather_impact = analysis_results.get('weather_impact', {})
            strongest_corr = weather_impact.get('strongest_correlation', 0)
            most_influential = weather_impact.get('most_influential', '')
            if strongest_corr > 0.5:
                insights.append(f"Strong weather impact: {most_influential} shows high correlation ({strongest_corr:.2f}) with delays")
            
            # Model insights
            if model_performance:
                r2_score = model_performance.get('basic_metrics', {}).get('r2_score', 0)
                if r2_score > 0.8:
                    insights.append(f"Excellent model performance: R² = {r2_score:.3f}")
                elif r2_score < 0.5:
                    insights.append(f"Model needs improvement: R² = {r2_score:.3f}")
            
            return insights
            
        except Exception as e:
            logger.error(f"Error extracting key insights: {e}")
            return ["Unable to generate insights"]