#!/usr/bin/env python3
"""
Supply Chain Oracle - Model Development
Simplified version that works without complex imports
"""

import pandas as pd
import numpy as np
import sys
import os
from datetime import datetime

# Add the parent directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

def main():
    print("🤖 Supply Chain Oracle - Model Development")
    print("=" * 50)
    
    # Create sample data for demonstration
    print("📊 Creating sample training data...")
    X, y = create_sample_training_data()
    
    print(f"Training data shape: {X.shape}")
    print(f"Target variable shape: {y.shape}")
    print(f"Features: {list(X.columns)}")
    
    # Basic analysis
    print("\n📈 Basic Data Analysis:")
    print(f"Average delay: {y.mean():.2f} hours")
    print(f"Max delay: {y.max():.2f} hours")
    print(f"Min delay: {y.min():.2f} hours")
    
    # Feature correlations
    correlations = X.corrwith(pd.Series(y))
    print("\n🔗 Feature-Delay Correlations:")
    for feature, corr in correlations.items():
        print(f"  {feature:25} | {corr:.3f}")
    
    # Try to import and use ML modules
    try_ml_training(X, y)

def create_sample_training_data():
    """Create sample training data"""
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
    
    return X, y

def try_ml_training(X, y):
    """Try to train ML models if available"""
    print("\n🎯 Attempting ML model training...")
    
    try:
        from src.ml_model.model_training import ModelTrainer
        
        model_trainer = ModelTrainer()
        performance = model_trainer.train_models(X, y, test_size=0.2)
        
        if performance:
            print("✅ Model training completed!")
            
            # Show model performance
            print("\n📈 Model Performance Comparison:")
            for model_name, scores in performance.items():
                print(f"{model_name:20} | R²: {scores['test_score']:.3f} | MAE: {scores['mae']:.2f}h")
            
            # Save model
            model_trainer.save_model()
            print("💾 Model saved to data/models/delay_predictor.pkl")
            
        else:
            print("❌ Model training failed!")
            
    except ImportError as e:
        print(f"⚠️ ML modules not available: {e}")
        print("   Install required packages: pip install scikit-learn joblib")
    except Exception as e:
        print(f"❌ ML training error: {e}")

if __name__ == '__main__':
    main()