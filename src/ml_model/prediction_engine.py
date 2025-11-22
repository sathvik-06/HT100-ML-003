import pandas as pd
import numpy as np
import joblib
from datetime import datetime, timedelta
from ..utils.config import config
from ..utils.logger import logger
from .feature_engineering import FeatureEngineer
from .model_training import ModelTrainer

class DelayPredictor:
    def __init__(self):
        self.model_trainer = ModelTrainer()
        self.feature_engineer = FeatureEngineer()
        self.model_loaded = False
        self.prediction_thresholds = {
            'low_risk': 2,      # hours
            'medium_risk': 6,   # hours
            'high_risk': 12     # hours
        }
    
    def load_model(self):
        """Load the trained model"""
        try:
            success = self.model_trainer.load_model()
            if success:
                self.model_loaded = True
                logger.info("Prediction model loaded successfully")
            return success
        except Exception as e:
            logger.error(f"Error loading prediction model: {e}")
            return False
    
    def predict_delays(self, weather_data, route_data, ship_speed=20):
        """Predict delays for a given route based on weather conditions"""
        try:
            if not self.model_loaded:
                logger.warning("Model not loaded, attempting to load...")
                if not self.load_model():
                    logger.error("Cannot make predictions without a trained model")
                    return self._get_fallback_predictions(weather_data, route_data)
            
            # Prepare features for prediction
            X_pred, _ = self.feature_engineer.prepare_full_dataset(
                weather_data, route_data, is_training=False
            )
            
            if X_pred.empty:
                logger.warning("No features available for prediction")
                return self._get_fallback_predictions(weather_data, route_data)
            
            # Make predictions
            delay_predictions = self.model_trainer.best_model.predict(X_pred)
            
            # Post-process predictions
            processed_predictions = self._process_predictions(
                delay_predictions, weather_data, route_data, ship_speed
            )
            
            logger.info(f"Delay predictions generated: {len(processed_predictions)} points")
            return processed_predictions
            
        except Exception as e:
            logger.error(f"Error predicting delays: {e}")
            return self._get_fallback_predictions(weather_data, route_data)
    
    def _process_predictions(self, raw_predictions, weather_data, route_data, ship_speed):
        """Process and enhance raw predictions"""
        try:
            predictions = []
            
            for i, (pred, (lat, lon)) in enumerate(zip(raw_predictions, route_data)):
                # Ensure prediction is non-negative
                delay_hours = max(0, pred)
                
                # Get weather data for this point
                weather_info = self._get_point_weather(weather_data, lat, lon)
                
                # Calculate risk level
                risk_level = self._calculate_risk_level(delay_hours, weather_info)
                
                # Calculate estimated arrival time impact
                base_hours = self._calculate_base_transit_time(route_data, i, ship_speed)
                estimated_total_hours = base_hours + delay_hours
                
                prediction_point = {
                    'point_id': i,
                    'latitude': lat,
                    'longitude': lon,
                    'predicted_delay_hours': round(delay_hours, 2),
                    'risk_level': risk_level,
                    'base_transit_hours': round(base_hours, 2),
                    'estimated_total_hours': round(estimated_total_hours, 2),
                    'weather_conditions': weather_info,
                    'timestamp': datetime.now(),
                    'confidence_score': self._calculate_confidence(weather_info, delay_hours)
                }
                
                predictions.append(prediction_point)
            
            return predictions
            
        except Exception as e:
            logger.error(f"Error processing predictions: {e}")
            return []
    
    def _get_point_weather(self, weather_data, lat, lon):
        """Get weather data for a specific point"""
        try:
            from geopy.distance import great_circle
            
            if not weather_data:
                return {}
            
            closest_weather = None
            min_distance = float('inf')
            
            for weather in weather_data:
                dist = great_circle((lat, lon), (weather['latitude'], weather['longitude'])).km
                if dist < min_distance:
                    min_distance = dist
                    closest_weather = weather
            
            return closest_weather if min_distance < 500 else {}
            
        except Exception as e:
            logger.error(f"Error getting point weather: {e}")
            return {}
    
    def _calculate_risk_level(self, delay_hours, weather_info):
        """Calculate risk level based on delay and weather conditions"""
        try:
            # Base risk from delay hours
            if delay_hours <= self.prediction_thresholds['low_risk']:
                base_risk = 'low'
            elif delay_hours <= self.prediction_thresholds['medium_risk']:
                base_risk = 'medium'
            else:
                base_risk = 'high'
            
            # Adjust based on severe weather conditions
            if weather_info:
                if (weather_info.get('wind_speed', 0) > 20 or 
                    weather_info.get('wave_height', 0) > 4 or
                    weather_info.get('visibility', 10) < 1):
                    return 'critical'
                elif (weather_info.get('wind_speed', 0) > 15 or 
                      weather_info.get('wave_height', 0) > 2.5):
                    # Upgrade risk level
                    if base_risk == 'low':
                        base_risk = 'medium'
                    elif base_risk == 'medium':
                        base_risk = 'high'
            
            return base_risk
            
        except Exception as e:
            logger.error(f"Error calculating risk level: {e}")
            return 'unknown'
    
    def _calculate_base_transit_time(self, route_data, current_index, ship_speed):
        """Calculate base transit time from start to current point"""
        try:
            from geopy.distance import great_circle
            
            if current_index == 0:
                return 0
            
            total_distance = 0
            for i in range(current_index):
                point1 = route_data[i]
                point2 = route_data[i + 1]
                distance_km = great_circle(point1, point2).km
                total_distance += distance_km
            
            # Convert to nautical miles and calculate time
            distance_nautical = total_distance * 0.539957
            time_hours = distance_nautical / ship_speed
            
            return time_hours
            
        except Exception as e:
            logger.error(f"Error calculating base transit time: {e}")
            return current_index * 10  # Fallback
    
    def _calculate_confidence(self, weather_info, delay_hours):
        """Calculate prediction confidence score"""
        try:
            confidence = 0.7  # Base confidence
            
            # Increase confidence if we have good weather data
            if weather_info and len(weather_info) > 5:
                confidence += 0.2
            
            # Adjust based on delay magnitude (more confident for larger delays)
            if delay_hours > 12:
                confidence += 0.1
            
            # Decrease confidence for edge cases
            if 0 < delay_hours < 2:
                confidence -= 0.1
            
            return min(max(confidence, 0.1), 0.95)  # Keep between 0.1 and 0.95
            
        except Exception as e:
            logger.error(f"Error calculating confidence: {e}")
            return 0.5
    
    def _get_fallback_predictions(self, weather_data, route_data):
        """Provide fallback predictions when model is unavailable"""
        try:
            predictions = []
            
            for i, (lat, lon) in enumerate(route_data):
                weather_info = self._get_point_weather(weather_data, lat, lon)
                
                # Simple rule-based fallback
                delay_hours = 0
                if weather_info:
                    delay_hours += max(0, weather_info.get('wind_speed', 0) - 10) * 0.3
                    delay_hours += max(0, weather_info.get('wave_height', 0) - 1) * 1.5
                    if weather_info.get('visibility', 10) < 5:
                        delay_hours += 2
                
                risk_level = self._calculate_risk_level(delay_hours, weather_info)
                
                predictions.append({
                    'point_id': i,
                    'latitude': lat,
                    'longitude': lon,
                    'predicted_delay_hours': round(delay_hours, 2),
                    'risk_level': risk_level,
                    'base_transit_hours': i * 5,  # Simplified
                    'estimated_total_hours': i * 5 + delay_hours,
                    'weather_conditions': weather_info,
                    'timestamp': datetime.now(),
                    'confidence_score': 0.6,
                    'is_fallback': True
                })
            
            logger.warning(f"Using fallback predictions for {len(predictions)} points")
            return predictions
            
        except Exception as e:
            logger.error(f"Error in fallback predictions: {e}")
            return []
    
    def get_route_summary(self, predictions):
        """Get overall summary for the entire route"""
        try:
            if not predictions:
                return {
                    'total_predicted_delay': 0,
                    'max_risk_level': 'low',
                    'average_confidence': 0,
                    'critical_points': 0,
                    'route_viability': 'high'
                }
            
            total_delay = sum(p['predicted_delay_hours'] for p in predictions)
            avg_confidence = np.mean([p['confidence_score'] for p in predictions])
            
            risk_levels = [p['risk_level'] for p in predictions]
            max_risk = max(risk_levels, key=lambda x: ['low', 'medium', 'high', 'critical'].index(x))
            
            critical_points = sum(1 for p in predictions if p['risk_level'] == 'critical')
            
            # Calculate route viability
            if critical_points > 3:
                viability = 'low'
            elif critical_points > 1:
                viability = 'medium'
            elif total_delay > 24:
                viability = 'medium'
            else:
                viability = 'high'
            
            summary = {
                'total_predicted_delay': round(total_delay, 2),
                'max_risk_level': max_risk,
                'average_confidence': round(avg_confidence, 2),
                'critical_points': critical_points,
                'route_viability': viability,
                'estimated_additional_days': round(total_delay / 24, 1)
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating route summary: {e}")
            return {}
    
    def explain_prediction(self, prediction_point):
        """Generate human-readable explanation for a prediction"""
        try:
            explanation_parts = []
            weather = prediction_point.get('weather_conditions', {})
            delay = prediction_point['predicted_delay_hours']
            
            if delay == 0:
                return "No significant delays expected. Weather conditions are favorable for shipping."
            
            # Wind explanation
            if weather.get('wind_speed', 0) > 15:
                explanation_parts.append(
                    f"High winds ({weather['wind_speed']} m/s) may reduce ship speed"
                )
            elif weather.get('wind_speed', 0) > 10:
                explanation_parts.append(
                    f"Moderate winds ({weather['wind_speed']} m/s) could cause minor delays"
                )
            
            # Wave explanation
            if weather.get('wave_height', 0) > 3:
                explanation_parts.append(
                    f"Large waves ({weather['wave_height']}m) may require route adjustments"
                )
            elif weather.get('wave_height', 0) > 1.5:
                explanation_parts.append(
                    f"Moderate waves ({weather['wave_height']}m) could slow progress"
                )
            
            # Visibility explanation
            if weather.get('visibility', 10) < 2:
                explanation_parts.append(
                    f"Poor visibility ({weather['visibility']}km) may reduce navigation speed"
                )
            
            # Combine explanations
            if explanation_parts:
                explanation = f"Expected delay: {delay} hours. " + " ".join(explanation_parts)
            else:
                explanation = f"Expected delay: {delay} hours due to general weather conditions."
            
            # Add risk context
            risk = prediction_point['risk_level']
            if risk == 'critical':
                explanation += " Consider rerouting or delaying departure."
            elif risk == 'high':
                explanation += " Monitor conditions closely."
            
            return explanation
            
        except Exception as e:
            logger.error(f"Error generating prediction explanation: {e}")
            return "Delay prediction based on current weather analysis."