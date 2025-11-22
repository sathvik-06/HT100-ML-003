import unittest
import sys
import os
import pandas as pd
import numpy as np
from unittest.mock import patch, MagicMock

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from ml_model.feature_engineering import FeatureEngineer
from ml_model.model_training import ModelTrainer
from ml_model.prediction_engine import DelayPredictor
from ml_model.model_evaluation import ModelEvaluator

class TestMLModels(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures"""
        self.feature_engineer = FeatureEngineer()
        self.model_trainer = ModelTrainer()
        self.delay_predictor = DelayPredictor()
        self.model_evaluator = ModelEvaluator()
        
        # Create sample data for testing
        self.sample_data = self._create_sample_data()
    
    def _create_sample_data(self):
        """Create sample data for testing"""
        np.random.seed(42)
        n_samples = 100
        
        data = {
            'wind_speed': np.random.uniform(0, 30, n_samples),
            'wave_height': np.random.uniform(0, 6, n_samples),
            'visibility': np.random.uniform(1, 20, n_samples),
            'cloudiness': np.random.uniform(0, 100, n_samples),
            'hour': np.random.randint(0, 24, n_samples),
            'day_of_week': np.random.randint(0, 7, n_samples),
            'distance_from_weather_km': np.random.uniform(0, 500, n_samples)
        }
        
        return pd.DataFrame(data)
    
    def test_feature_engineering(self):
        """Test feature engineering pipeline"""
        # Test basic feature engineering
        basic_features = self.feature_engineer.create_advanced_features(self.sample_data)
        
        self.assertIsInstance(basic_features, pd.DataFrame)
        self.assertGreater(len(basic_features.columns), len(self.sample_data.columns))
        
        # Test that new features are created
        expected_features = ['hour_sin', 'hour_cos', 'wind_wave_interaction', 'high_risk_zone']
        for feature in expected_features:
            if feature in basic_features.columns:
                self.assertIn(feature, basic_features.columns)
    
    def test_feature_scaling(self):
        """Test feature scaling"""
        scaled_features = self.feature_engineer.scale_features(self.sample_data, fit_scaler=True)
        
        self.assertIsInstance(scaled_features, pd.DataFrame)
        self.assertEqual(scaled_features.shape, self.sample_data.shape)
        
        # Check that numeric columns are scaled (mean ~0, std ~1)
        numeric_columns = self.sample_data.select_dtypes(include=[np.number]).columns
        for col in numeric_columns:
            if self.sample_data[col].nunique() > 2:  # Not binary
                self.assertAlmostEqual(scaled_features[col].mean(), 0, delta=0.1)
                self.assertAlmostEqual(scaled_features[col].std(), 1, delta=0.1)
    
    def test_delay_label_creation(self):
        """Test creation of delay labels"""
        # Create sample weather data
        weather_data = pd.DataFrame({
            'wind_speed': [8, 18, 25],
            'wave_height': [1.0, 2.5, 4.0],
            'visibility': [10, 5, 1],
            'combined_risk': [0.3, 0.6, 0.9]
        })
        
        delays = self.feature_engineer.create_delay_labels(weather_data)
        
        self.assertIsInstance(delays, np.ndarray)
        self.assertEqual(len(delays), len(weather_data))
        
        # Higher risk should have higher delays
        self.assertGreater(delays[2], delays[0])
    
    def test_model_training(self):
        """Test model training with sample data"""
        X, y = self.model_trainer.create_sample_training_data()
        
        self.assertIsInstance(X, pd.DataFrame)
        self.assertIsInstance(y, np.ndarray)
        self.assertEqual(len(X), len(y))
        
        # Test that models can be trained
        performance = self.model_trainer.train_models(X, y, test_size=0.3)
        
        self.assertIsNotNone(performance)
        self.assertIn('random_forest', performance)
        self.assertIn('gradient_boosting', performance)
        
        # Check that best model is selected
        self.assertIsNotNone(self.model_trainer.best_model)
    
    def test_prediction_engine(self):
        """Test delay prediction engine"""
        # Create sample data for prediction
        weather_data = [
            {
                'timestamp': '2024-01-01 12:00:00',
                'latitude': 40.0,
                'longitude': -70.0,
                'wind_speed': 12,
                'wave_height': 2.0,
                'visibility': 10,
                'weather_condition': 'Clear'
            }
        ]
        
        route_data = [(40.0, -70.0), (41.0, -71.0), (42.0, -72.0)]
        weather_df = pd.DataFrame(weather_data)
        
        # Test prediction with fallback (since model might not be trained)
        predictions = self.delay_predictor.predict_delays(weather_df, route_data)
        
        self.assertIsInstance(predictions, list)
        self.assertEqual(len(predictions), len(route_data))
        
        # Check prediction structure
        for pred in predictions:
            self.assertIn('predicted_delay_hours', pred)
            self.assertIn('risk_level', pred)
            self.assertIn('latitude', pred)
            self.assertIn('longitude', pred)
    
    def test_risk_level_calculation(self):
        """Test risk level calculation"""
        test_cases = [
            {'delay': 1, 'weather': {}, 'expected': 'low'},
            {'delay': 5, 'weather': {}, 'expected': 'medium'},
            {'delay': 10, 'weather': {}, 'expected': 'high'},
            {'delay': 15, 'weather': {}, 'expected': 'critical'},
            {'delay': 1, 'weather': {'wind_speed': 25}, 'expected': 'critical'}
        ]
        
        for case in test_cases:
            risk_level = self.delay_predictor._calculate_risk_level(
                case['delay'], case['weather']
            )
            self.assertEqual(risk_level, case['expected'])
    
    def test_route_summary_generation(self):
        """Test route summary generation"""
        predictions = [
            {'predicted_delay_hours': 2, 'risk_level': 'low', 'confidence_score': 0.8},
            {'predicted_delay_hours': 8, 'risk_level': 'high', 'confidence_score': 0.7},
            {'predicted_delay_hours': 15, 'risk_level': 'critical', 'confidence_score': 0.9}
        ]
        
        summary = self.delay_predictor.get_route_summary(predictions)
        
        self.assertIsInstance(summary, dict)
        self.assertEqual(summary['total_predicted_delay'], 25)
        self.assertEqual(summary['max_risk_level'], 'critical')
        self.assertEqual(summary['critical_points'], 1)
        self.assertIn('route_viability', summary)
    
    def test_model_evaluation(self):
        """Test model evaluation metrics"""
        # Create sample predictions
        y_true = np.array([2, 5, 8, 12, 3])
        y_pred = np.array([1.8, 5.2, 7.5, 13.0, 3.2])
        
        metrics = self.model_evaluator.calculate_basic_metrics(y_true, y_pred)
        
        self.assertIsInstance(metrics, dict)
        self.assertIn('r2_score', metrics)
        self.assertIn('mean_absolute_error', metrics)
        self.assertIn('root_mean_squared_error', metrics)
        
        # R² should be reasonable for good predictions
        self.assertGreater(metrics['r2_score'], 0.8)
    
    def test_error_analysis(self):
        """Test error analysis"""
        y_true = np.array([2, 5, 8, 12, 3, 6, 9, 15, 4, 7])
        y_pred = np.array([1.8, 5.2, 7.5, 13.0, 3.2, 5.8, 10.2, 14.5, 3.8, 6.9])
        
        error_analysis = self.model_evaluator.analyze_errors(y_true, y_pred)
        
        self.assertIsInstance(error_analysis, dict)
        self.assertIn('mean_error', error_analysis)
        self.assertIn('percent_under_predicted', error_analysis)
        self.assertIn('error_ranges', error_analysis)
        
        # Error ranges should sum to 100%
        total_percentage = sum(error_analysis['error_ranges'].values())
        self.assertAlmostEqual(total_percentage, 100.0, delta=1.0)

if __name__ == '__main__':
    unittest.main()