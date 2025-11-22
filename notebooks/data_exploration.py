#!/usr/bin/env python3
"""
Supply Chain Oracle - Data Exploration
Shipment Delay Prediction Analysis
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import sys
import os

# Add the parent directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

print("✅ Python path configured")

def main():
    print("🚢 Supply Chain Oracle - Data Exploration")
    print("=" * 50)
    
    # 1. Sample Data Generation
    print("📊 Generating sample data...")
    np.random.seed(42)
    n_samples = 1000

    sample_data = {
        'shipment_id': range(1, n_samples + 1),
        'start_port': np.random.choice(['SIN', 'SHA', 'RTM', 'DXB', 'LAX'], n_samples),
        'end_port': np.random.choice(['SIN', 'SHA', 'RTM', 'DXB', 'LAX', 'JKT', 'NYC'], n_samples),
        'distance_nautical_miles': np.random.uniform(500, 8000, n_samples),
        'ship_speed_knots': np.random.uniform(15, 25, n_samples),
        'wind_speed': np.random.uniform(0, 30, n_samples),
        'wave_height': np.random.uniform(0, 6, n_samples),
        'visibility_km': np.random.uniform(1, 20, n_samples),
        'expected_duration_days': np.random.uniform(5, 30, n_samples),
        'actual_duration_days': np.random.uniform(6, 35, n_samples)
    }

    df = pd.DataFrame(sample_data)
    df['delay_days'] = df['actual_duration_days'] - df['expected_duration_days']
    df['delay_hours'] = df['delay_days'] * 24

    print("✅ Sample Data Overview:")
    print(f"Dataset shape: {df.shape}")
    print(f"Columns: {list(df.columns)}")
    
    # Show basic analysis without ML imports
    basic_analysis(df)
    
    # Try ML analysis (optional)
    try_ml_analysis(df)

def basic_analysis(df):
    """Perform basic data analysis without ML dependencies"""
    print("\n📈 Basic Statistics:")
    print(df.describe())

    print("\n🚢 Port Statistics:")
    print(f"Start ports: {df['start_port'].unique()}")
    print(f"End ports: {df['end_port'].unique()}")

    print("\n⏰ Delay Analysis:")
    print(f"Average delay: {df['delay_hours'].mean():.2f} hours")
    print(f"Max delay: {df['delay_hours'].max():.2f} hours")
    print(f"Min delay: {df['delay_hours'].min():.2f} hours")
    print(f"Delayed shipments: {(df['delay_hours'] > 0).sum()} / {len(df)}")

    # Create basic visualizations
    create_basic_visualizations(df)

def create_basic_visualizations(df):
    """Create basic visualizations without complex dependencies"""
    print("\n📊 Creating basic visualizations...")
    
    try:
        # Simple histogram of delays
        plt.figure(figsize=(10, 6))
        plt.hist(df['delay_hours'], bins=30, alpha=0.7, color='skyblue', edgecolor='black')
        plt.title('Distribution of Shipment Delays')
        plt.xlabel('Delay (hours)')
        plt.ylabel('Frequency')
        plt.grid(True, alpha=0.3)
        
        # Save the plot
        os.makedirs('../data/visualization', exist_ok=True)
        plt.savefig('../data/visualization/delay_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ Basic visualization saved: delay_distribution.png")
        
        # Correlation analysis
        numeric_cols = ['distance_nautical_miles', 'ship_speed_knots', 'wind_speed', 
                        'wave_height', 'visibility_km', 'delay_hours']
        corr_matrix = df[numeric_cols].corr()
        
        print("\n🔗 Correlation Analysis:")
        print("Wind Speed vs Delay:", f"{corr_matrix.loc['wind_speed', 'delay_hours']:.3f}")
        print("Wave Height vs Delay:", f"{corr_matrix.loc['wave_height', 'delay_hours']:.3f}")
        print("Visibility vs Delay:", f"{corr_matrix.loc['visibility_km', 'delay_hours']:.3f}")
        
    except Exception as e:
        print(f"⚠️ Visualization error: {e}")

def try_ml_analysis(df):
    """Try to perform ML analysis if modules are available"""
    print("\n🤖 Attempting ML analysis...")
    
    try:
        from src.ml_model.feature_engineering import FeatureEngineer
        
        feature_engineer = FeatureEngineer()
        advanced_features = feature_engineer.create_advanced_features(df)
        
        print(f"✅ Feature engineering successful!")
        print(f"Original features: {len(df.columns)}")
        print(f"Advanced features: {len(advanced_features.columns)}")
        
        new_features = [col for col in advanced_features.columns if col not in df.columns]
        print(f"New engineered features: {new_features[:5]}...")
        
    except ImportError as e:
        print(f"⚠️ ML modules not available: {e}")
        print("   Running in basic mode only")
    except Exception as e:
        print(f"⚠️ ML analysis error: {e}")

if __name__ == '__main__':
    main()