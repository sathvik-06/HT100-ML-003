import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.svm import SVR
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings('ignore')
from ..utils.config import config
from ..utils.logger import logger

class ModelTrainer:
    def __init__(self):
        self.model_config = config.get_model_config()
        self.models = {}
        self.best_model = None
        self.feature_importance = {}
        
    def train_models(self, X, y, test_size=0.2, random_state=42):
        """Train multiple models and select the best one"""
        try:
            if X.empty or len(y) == 0:
                logger.error("No data available for training")
                return None
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=test_size, random_state=random_state
            )
            
            logger.info(f"Training data: {X_train.shape}, Test data: {X_test.shape}")
            
            # Define models to train
            models = {
                'random_forest': RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    random_state=random_state,
                    n_jobs=-1
                ),
                'gradient_boosting': GradientBoostingRegressor(
                    n_estimators=100,
                    max_depth=6,
                    random_state=random_state
                ),
                'linear_regression': LinearRegression(),
                'svr': SVR(kernel='rbf', C=1.0)
            }
            
            # Train and evaluate each model
            model_performance = {}
            
            for name, model in models.items():
                logger.info(f"Training {name}...")
                
                # Train model
                model.fit(X_train, y_train)
                self.models[name] = model
                
                # Evaluate model
                train_score, test_score, mae, rmse = self.evaluate_model(
                    model, X_train, X_test, y_train, y_test
                )
                
                model_performance[name] = {
                    'train_score': train_score,
                    'test_score': test_score,
                    'mae': mae,
                    'rmse': rmse,
                    'model': model
                }
                
                logger.info(
                    f"{name} - Train R²: {train_score:.3f}, "
                    f"Test R²: {test_score:.3f}, MAE: {mae:.2f}h, RMSE: {rmse:.2f}h"
                )
            
            # Select best model based on test score
            best_model_name = max(
                model_performance.keys(),
                key=lambda x: model_performance[x]['test_score']
            )
            
            self.best_model = model_performance[best_model_name]['model']
            
            # Calculate feature importance for tree-based models
            if hasattr(self.best_model, 'feature_importances_'):
                self.feature_importance = dict(zip(
                    X.columns, self.best_model.feature_importances_
                ))
            
            logger.info(f"Best model: {best_model_name} with R²: {model_performance[best_model_name]['test_score']:.3f}")
            
            return model_performance
            
        except Exception as e:
            logger.error(f"Error training models: {e}")
            return None
    
    def evaluate_model(self, model, X_train, X_test, y_train, y_test):
        """Evaluate model performance"""
        try:
            # Predictions
            y_train_pred = model.predict(X_train)
            y_test_pred = model.predict(X_test)
            
            # Scores
            train_score = r2_score(y_train, y_train_pred)
            test_score = r2_score(y_test, y_test_pred)
            
            # Errors
            mae = mean_absolute_error(y_test, y_test_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_test_pred))
            
            return train_score, test_score, mae, rmse
            
        except Exception as e:
            logger.error(f"Error evaluating model: {e}")
            return 0, 0, float('inf'), float('inf')
    
    def hyperparameter_tuning(self, X, y, model_name='random_forest'):
        """Perform hyperparameter tuning for the best model"""
        try:
            if model_name not in self.models:
                logger.error(f"Model {model_name} not found")
                return None
            
            param_grids = {
                'random_forest': {
                    'n_estimators': [50, 100, 200],
                    'max_depth': [5, 10, 15, None],
                    'min_samples_split': [2, 5, 10],
                    'min_samples_leaf': [1, 2, 4]
                },
                'gradient_boosting': {
                    'n_estimators': [50, 100, 200],
                    'learning_rate': [0.01, 0.1, 0.2],
                    'max_depth': [3, 4, 5, 6],
                    'subsample': [0.8, 0.9, 1.0]
                }
            }
            
            if model_name not in param_grids:
                logger.warning(f"No parameter grid defined for {model_name}")
                return self.models[model_name]
            
            logger.info(f"Performing hyperparameter tuning for {model_name}...")
            
            grid_search = GridSearchCV(
                self.models[model_name],
                param_grids[model_name],
                cv=5,
                scoring='r2',
                n_jobs=-1,
                verbose=1
            )
            
            grid_search.fit(X, y)
            
            logger.info(f"Best parameters: {grid_search.best_params_}")
            logger.info(f"Best cross-validation score: {grid_search.best_score_:.3f}")
            
            self.models[model_name] = grid_search.best_estimator_
            self.best_model = grid_search.best_estimator_
            
            return grid_search.best_estimator_
            
        except Exception as e:
            logger.error(f"Error in hyperparameter tuning: {e}")
            return self.models.get(model_name)
    
    def cross_validate_model(self, X, y, cv=5):
        """Perform cross-validation on the best model"""
        try:
            if self.best_model is None:
                logger.error("No model available for cross-validation")
                return None
            
            cv_scores = cross_val_score(self.best_model, X, y, cv=cv, scoring='r2')
            
            logger.info(f"Cross-validation R² scores: {cv_scores}")
            logger.info(f"Mean CV R²: {cv_scores.mean():.3f} (+/- {cv_scores.std() * 2:.3f})")
            
            return cv_scores
            
        except Exception as e:
            logger.error(f"Error in cross-validation: {e}")
            return None
    
    def save_model(self, file_path=None):
        """Save the trained model and feature engineering objects"""
        try:
            if file_path is None:
                file_path = self.model_config['model_path']
            
            # Create save object
            model_artifacts = {
                'best_model': self.best_model,
                'models': self.models,
                'feature_importance': self.feature_importance,
                'model_config': self.model_config
            }
            
            # Ensure directory exists
            import os
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            joblib.dump(model_artifacts, file_path)
            logger.info(f"Model saved to {file_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error saving model: {e}")
            return False
    
    def load_model(self, file_path=None):
        """Load a trained model"""
        try:
            if file_path is None:
                file_path = self.model_config['model_path']
            
            model_artifacts = joblib.load(file_path)
            
            self.best_model = model_artifacts['best_model']
            self.models = model_artifacts['models']
            self.feature_importance = model_artifacts['feature_importance']
            
            logger.info(f"Model loaded from {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return False
    
    def get_feature_importance(self, top_n=10):
        """Get top N most important features"""
        try:
            if not self.feature_importance:
                logger.warning("No feature importance data available")
                return {}
            
            sorted_importance = sorted(
                self.feature_importance.items(),
                key=lambda x: x[1],
                reverse=True
            )[:top_n]
            
            return dict(sorted_importance)
            
        except Exception as e:
            logger.error(f"Error getting feature importance: {e}")
            return {}
    
    def create_sample_training_data(self):
        """Create sample training data for demonstration"""
        try:
            # Generate synthetic training data
            np.random.seed(42)
            n_samples = 1000
            
            synthetic_data = {
                'wind_speed': np.random.uniform(0, 30, n_samples),
                'wave_height': np.random.uniform(0, 6, n_samples),
                'visibility': np.random.uniform(1, 20, n_samples),
                'cloudiness': np.random.uniform(0, 100, n_samples),
                'hour': np.random.randint(0, 24, n_samples),
                'day_of_week': np.random.randint(0, 7, n_samples),
                'distance_from_weather_km': np.random.uniform(0, 500, n_samples)
            }
            
            X = pd.DataFrame(synthetic_data)
            
            # Create realistic delay targets
            y = (
                X['wind_speed'] * 0.1 +
                X['wave_height'] * 2 +
                (10 - np.minimum(X['visibility'], 10)) * 0.5 +
                np.random.normal(0, 2, n_samples)
            )
            
            # Ensure no negative delays
            y = np.maximum(y, 0)
            
            logger.info(f"Created synthetic training data: {X.shape}")
            return X, y
            
        except Exception as e:
            logger.error(f"Error creating sample data: {e}")
            return pd.DataFrame(), np.array([])