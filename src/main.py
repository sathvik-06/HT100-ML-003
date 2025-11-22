import sys
import os
import pandas as pd
from datetime import datetime
import numpy as np
# Add the src directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data_collection.weather_api import WeatherCollector, MarineWeatherCollector
from src.data_collection.maritime_api import ShippingDataCollector
from src.data_collection.route_optimizer import RouteOptimizer
from src.data_collection.data_cleaner import DataCleaner
from src.ml_model.feature_engineering import FeatureEngineer
from src.ml_model.model_training import ModelTrainer
from src.ml_model.prediction_engine import DelayPredictor
from src.ml_model.model_evaluation import ModelEvaluator
from src.visualization.dashboard import Dashboard
from src.utils.config import config
from src.utils.logger import logger

class SupplyChainOracle:
    def __init__(self):
        self.weather_collector = WeatherCollector()
        self.marine_collector = MarineWeatherCollector()
        self.shipping_collector = ShippingDataCollector()
        self.route_optimizer = RouteOptimizer()
        self.data_cleaner = DataCleaner()
        self.feature_engineer = FeatureEngineer()
        self.model_trainer = ModelTrainer()
        self.delay_predictor = DelayPredictor()
        self.model_evaluator = ModelEvaluator()
        self.dashboard = Dashboard()
        
        logger.info("Supply Chain Oracle initialized")
    
    def train_model(self, use_sample_data=True):
        """Train the delay prediction model"""
        try:
            logger.info("Starting model training...")
            
            if use_sample_data:
                # Use sample data for demonstration
                X, y = self.model_trainer.create_sample_training_data()
            else:
                # In real implementation, load historical data
                X, y = self.load_historical_data()
            
            if X.empty or len(y) == 0:
                logger.error("No training data available")
                return False
            
            # Train models
            performance = self.model_trainer.train_models(X, y)
            
            if performance:
                # Perform hyperparameter tuning on best model
                best_model_name = max(performance.keys(), 
                                    key=lambda x: performance[x]['test_score'])
                self.model_trainer.hyperparameter_tuning(X, y, best_model_name)
                
                # Cross-validation
                cv_scores = self.model_trainer.cross_validate_model(X, y)
                
                # Comprehensive evaluation
                best_model = self.model_trainer.best_model
                y_pred = best_model.predict(X)
                evaluation = self.model_evaluator.comprehensive_evaluation(
                    best_model, X, y, y_pred, 
                    self.model_trainer.get_feature_importance()
                )
                
                # Save model
                self.model_trainer.save_model()
                
                # Generate performance report
                report = self.model_evaluator.generate_performance_report(
                    evaluation, best_model_name
                )
                
                logger.info("Model training completed successfully")
                return True
            else:
                logger.error("Model training failed")
                return False
                
        except Exception as e:
            logger.error(f"Error in model training: {e}")
            return False
    
    def predict_shipment_delay(self, start_port, end_port, ship_speed=20):
        """Predict delays for a shipment route"""
        try:
            logger.info(f"Predicting delays for route: {start_port} -> {end_port}")
            
            # Get route information
            route_info = self.shipping_collector.get_route_info(start_port, end_port)
            if not route_info:
                logger.error(f"Could not get route info for {start_port} -> {end_port}")
                return None
            
            # Calculate initial route
            start_coord = (route_info['start_lat'], route_info['start_lon'])
            end_coord = (route_info['end_lat'], route_info['end_lon'])
            initial_route = self.route_optimizer.calculate_initial_route(
                start_coord, end_coord
            )
            
            # Get weather data along route
            weather_data = self.weather_collector.get_route_weather(initial_route)
            
            if not weather_data:
                logger.warning("No weather data available, using fallback")
                # Create simulated weather data
                weather_data = self._create_simulated_weather(initial_route)
            
            # Clean and prepare data
            weather_df = self.data_cleaner.clean_weather_data(weather_data)
            
            # Predict delays
            predictions = self.delay_predictor.predict_delays(
                weather_df, initial_route, ship_speed
            )
            
            # Get route summary
            route_summary = self.delay_predictor.get_route_summary(predictions)
            
            # Generate alternative routes
            alternative_routes = self.route_optimizer.calculate_alternative_routes(
                start_coord, end_coord, weather_data
            )
            
            # Prepare results
            results = {
                'route_info': route_info,
                'initial_route': initial_route,
                'weather_data': weather_data,
                'predictions': predictions,
                'route_summary': route_summary,
                'alternative_routes': alternative_routes,
                'timestamp': datetime.now()
            }
            
            logger.info(f"Prediction completed. Total delay: {route_summary['total_predicted_delay']} hours")
            return results
            
        except Exception as e:
            logger.error(f"Error predicting shipment delay: {e}")
            return None
    
    def optimize_route(self, start_port, end_port, ship_speed=20):
        """Find optimal route considering weather conditions"""
        try:
            logger.info(f"Optimizing route: {start_port} -> {end_port}")
            
            # Get base prediction
            base_results = self.predict_shipment_delay(start_port, end_port, ship_speed)
            if not base_results:
                return None
            
            # Evaluate alternative routes
            best_alternative = None
            best_score = float('inf')
            
            for alt_route in base_results['alternative_routes']:
                # Get weather for alternative route
                alt_weather = self.weather_collector.get_route_weather(alt_route['route'])
                alt_weather_df = self.data_cleaner.clean_weather_data(alt_weather)
                
                # Predict delays for alternative
                alt_predictions = self.delay_predictor.predict_delays(
                    alt_weather_df, alt_route['route'], ship_speed
                )
                alt_summary = self.delay_predictor.get_route_summary(alt_predictions)
                
                # Calculate optimization score (distance + delay impact)
                delay_impact = alt_summary['total_predicted_delay'] * 1000  # Convert to cost-like units
                distance_cost = alt_route['distance'] * 10  # Distance cost
                total_score = delay_impact + distance_cost
                
                alt_route['predictions'] = alt_predictions
                alt_route['summary'] = alt_summary
                alt_route['optimization_score'] = total_score
                
                if total_score < best_score:
                    best_score = total_score
                    best_alternative = alt_route
            
            # Prepare optimization results
            optimization_results = {
                'original_route': base_results,
                'best_alternative': best_alternative,
                'all_alternatives': base_results['alternative_routes'],
                'optimization_improvement': base_results['route_summary']['total_predicted_delay'] - best_alternative['summary']['total_predicted_delay'],
                'timestamp': datetime.now()
            }
            
            logger.info(f"Route optimization completed. Improvement: {optimization_results['optimization_improvement']:.2f} hours")
            return optimization_results
            
        except Exception as e:
            logger.error(f"Error optimizing route: {e}")
            return None
    
    def _create_simulated_weather(self, route_coordinates):
        """Create simulated weather data for demonstration"""
        try:
            simulated_weather = []
            
            for i, (lat, lon) in enumerate(route_coordinates):
                # Simulate varying weather conditions along route
                base_wind = 8 + (i % 5)  # Varying wind
                base_waves = 1.2 + (i % 3) * 0.5  # Varying waves
                
                weather_point = {
                    'timestamp': datetime.now(),
                    'latitude': lat,
                    'longitude': lon,
                    'temperature': 15 + (i % 10),
                    'humidity': 60 + (i % 30),
                    'pressure': 1010 + (i % 20),
                    'wind_speed': base_wind,
                    'wind_direction': (i * 30) % 360,
                    'visibility': 10 - (i % 3),
                    'weather_condition': ['Clear', 'Cloudy', 'Rain'][i % 3],
                    'description': 'Simulated weather data',
                    'cloudiness': (i * 10) % 100,
                    'wave_height': base_waves,
                    'sea_condition': ['Calm', 'Slight', 'Moderate'][int(base_waves) % 3]
                }
                simulated_weather.append(weather_point)
            
            return simulated_weather
            
        except Exception as e:
            logger.error(f"Error creating simulated weather: {e}")
            return []
    
    def load_historical_data(self):
        """Load historical data for training (to be implemented)"""
        # This would load from database or files in a real implementation
        logger.info("Loading historical data...")
        return pd.DataFrame(), np.array([])
    
    def run_demo(self):
        """Run a complete demonstration of the system"""
        try:
            logger.info("Starting system demonstration...")
            
            # Demo ports
            demo_routes = [
                ('SIN', 'SHA'),  # Singapore to Shanghai
                ('RTM', 'DXB'),  # Rotterdam to Dubai
                ('LAX', 'JKT')   # Los Angeles to Jakarta
            ]
            
            results = []
            
            for start_port, end_port in demo_routes:
                logger.info(f"Demo: {start_port} -> {end_port}")
                
                # Get prediction
                prediction_result = self.predict_shipment_delay(start_port, end_port)
                if prediction_result:
                    results.append(prediction_result)
                    
                    # Display summary
                    summary = prediction_result['route_summary']
                    print(f"\n--- Route: {start_port} -> {end_port} ---")
                    print(f"Total Predicted Delay: {summary['total_predicted_delay']} hours")
                    print(f"Max Risk Level: {summary['max_risk_level']}")
                    print(f"Route Viability: {summary['route_viability']}")
                    print(f"Critical Points: {summary['critical_points']}")
            
            # Display dashboard
            if results:
                self.dashboard.display_multiple_routes(results)
            
            logger.info("System demonstration completed")
            return results
            
        except Exception as e:
            logger.error(f"Error in demo: {e}")
            return []

def main():
    """Main application entry point"""
    try:
        print("🚢 Supply Chain Oracle - Shipment Delay Predictor")
        print("=" * 50)
        
        # Initialize system
        oracle = SupplyChainOracle()
        
        # Check if model exists, otherwise train
        if not os.path.exists('data/models/delay_predictor.pkl'):
            print("Training model...")
            oracle.train_model(use_sample_data=True)
        
        # Load prediction model
        print("Loading prediction model...")
        oracle.delay_predictor.load_model()
        
        # Run demo
        print("Running demonstration...")
        results = oracle.run_demo()
        
        if results:
            print(f"\n✅ Demonstration completed successfully! Processed {len(results)} routes.")
        else:
            print("\n❌ Demonstration failed. Check logs for details.")
        
        # Option to run specific prediction
        print("\nWould you like to predict a specific route? (y/n)")
        user_input = input().strip().lower()
        
        if user_input == 'y':
            print("Enter start port code (e.g., SIN, SHA, RTM):")
            start_port = input().strip().upper()
            print("Enter end port code (e.g., SIN, SHA, RTM):")
            end_port = input().strip().upper()
            print("Enter ship speed in knots (default 20):")
            speed_input = input().strip()
            ship_speed = float(speed_input) if speed_input else 20.0
            
            result = oracle.predict_shipment_delay(start_port, end_port, ship_speed)
            if result:
                summary = result['route_summary']
                print(f"\n📊 Prediction Results for {start_port} -> {end_port}:")
                print(f"Total Delay: {summary['total_predicted_delay']} hours")
                print(f"Risk Level: {summary['max_risk_level']}")
                print(f"Viability: {summary['route_viability']}")
                print(f"Additional Days: {summary['estimated_additional_days']}")
                
                # Show explanation for first critical point
                critical_points = [p for p in result['predictions'] if p['risk_level'] in ['high', 'critical']]
                if critical_points:
                    explanation = oracle.delay_predictor.explain_prediction(critical_points[0])
                    print(f"\n⚠️ Critical Point Explanation:")
                    print(explanation)
        
        print("\nThank you for using Supply Chain Oracle!")
        
    except Exception as e:
        logger.error(f"Application error: {e}")
        print(f"❌ An error occurred: {e}")

if __name__ == "__main__":
    main()