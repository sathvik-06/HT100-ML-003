import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.feature_selection import SelectKBest, f_regression
import warnings
warnings.filterwarnings('ignore')
from ..utils.logger import logger

class FeatureEngineer:
    def __init__(self):
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_selector = None
        
    def create_advanced_features(self, df):
        """Create advanced features for delay prediction"""
        try:
            features_df = df.copy()
            
            # Time-based cyclical features
            if 'hour' in features_df.columns:
                features_df['hour_sin'] = np.sin(2 * np.pi * features_df['hour'] / 24)
                features_df['hour_cos'] = np.cos(2 * np.pi * features_df['hour'] / 24)
            
            if 'day_of_week' in features_df.columns:
                features_df['day_sin'] = np.sin(2 * np.pi * features_df['day_of_week'] / 7)
                features_df['day_cos'] = np.cos(2 * np.pi * features_df['day_of_week'] / 7)
            
            # Weather interaction features
            if all(col in features_df.columns for col in ['wind_speed', 'wave_height']):
                features_df['wind_wave_interaction'] = features_df['wind_speed'] * features_df['wave_height']
                features_df['weather_severity'] = (
                    features_df['wind_speed'] * 0.4 + 
                    features_df['wave_height'] * 0.3 + 
                    (10 - features_df['visibility']) * 0.3
                )
            
            # Risk category features
            features_df['high_risk_zone'] = (
                (features_df['wind_speed'] > 15) | 
                (features_df['wave_height'] > 2.5) | 
                (features_df['visibility'] < 2)
            ).astype(int)
            
            features_df['medium_risk_zone'] = (
                ((features_df['wind_speed'] > 10) & (features_df['wind_speed'] <= 15)) | 
                ((features_df['wave_height'] > 1.5) & (features_df['wave_height'] <= 2.5)) | 
                ((features_df['visibility'] >= 2) & (features_df['visibility'] < 5))
            ).astype(int)
            
            # Rolling statistics for sequential data
            if len(features_df) > 5:
                for window in [3, 5]:
                    for col in ['wind_speed', 'wave_height', 'visibility']:
                        if col in features_df.columns:
                            features_df[f'{col}_rolling_mean_{window}'] = (
                                features_df[col].rolling(window=window, min_periods=1).mean()
                            )
                            features_df[f'{col}_rolling_std_{window}'] = (
                                features_df[col].rolling(window=window, min_periods=1).std()
                            )
            
            # Distance-based features
            if 'distance_from_weather_km' in features_df.columns:
                features_df['distance_category'] = pd.cut(
                    features_df['distance_from_weather_km'],
                    bins=[0, 50, 200, float('inf')],
                    labels=['close', 'medium', 'far']
                )
            
            # Seasonality features (simplified)
            features_df['is_night'] = features_df['hour'].apply(
                lambda x: 1 if x < 6 or x > 18 else 0
            )
            
            # Emergency conditions
            features_df['storm_conditions'] = (
                (features_df['wind_speed'] > 20) | 
                (features_df['wave_height'] > 4) |
                (features_df['visibility'] < 1)
            ).astype(int)
            
            logger.info(f"Advanced features created. Total features: {len(features_df.columns)}")
            return features_df
            
        except Exception as e:
            logger.error(f"Error creating advanced features: {e}")
            return df
    
    def encode_categorical_features(self, df):
        """Encode categorical variables"""
        try:
            df_encoded = df.copy()
            
            categorical_columns = df_encoded.select_dtypes(include=['object', 'category']).columns
            
            for col in categorical_columns:
                if col not in self.label_encoders:
                    self.label_encoders[col] = LabelEncoder()
                
                # Handle new categories during inference
                mask = df_encoded[col].isin(self.label_encoders[col].classes_)
                if not mask.all():
                    # For new categories, use most frequent class
                    most_frequent = df_encoded[col].mode()[0] if not df_encoded[col].empty else 'unknown'
                    df_encoded.loc[~mask, col] = most_frequent
                
                df_encoded[col] = self.label_encoders[col].transform(df_encoded[col])
            
            logger.info(f"Encoded {len(categorical_columns)} categorical features")
            return df_encoded
            
        except Exception as e:
            logger.error(f"Error encoding categorical features: {e}")
            return df
    
    def scale_features(self, df, fit_scaler=True):
        """Scale numerical features"""
        try:
            numerical_columns = df.select_dtypes(include=[np.number]).columns.tolist()
            
            # Remove binary columns from scaling
            binary_columns = [col for col in numerical_columns if df[col].nunique() == 2]
            scale_columns = [col for col in numerical_columns if col not in binary_columns]
            
            if fit_scaler:
                scaled_values = self.scaler.fit_transform(df[scale_columns])
            else:
                scaled_values = self.scaler.transform(df[scale_columns])
            
            scaled_df = df.copy()
            scaled_df[scale_columns] = scaled_values
            
            logger.info(f"Scaled {len(scale_columns)} numerical features")
            return scaled_df
            
        except Exception as e:
            logger.error(f"Error scaling features: {e}")
            return df
    
    def select_best_features(self, X, y, k=15):
        """Select best features using statistical tests"""
        try:
            if len(X.columns) <= k:
                return X, list(X.columns)
            
            self.feature_selector = SelectKBest(score_func=f_regression, k=k)
            X_selected = self.feature_selector.fit_transform(X, y)
            
            selected_features = X.columns[self.feature_selector.get_support()].tolist()
            
            logger.info(f"Selected top {k} features: {selected_features}")
            return pd.DataFrame(X_selected, columns=selected_features, index=X.index), selected_features
            
        except Exception as e:
            logger.error(f"Error in feature selection: {e}")
            return X, list(X.columns)
    
    def create_delay_labels(self, weather_data, base_speed=20, risk_threshold=0.7):
        """Create target labels for delay prediction"""
        try:
            delays = []
            
            for _, row in weather_data.iterrows():
                delay_hours = 0
                
                # Base delay calculation
                if row.get('wind_speed', 0) > 15:
                    delay_hours += (row['wind_speed'] - 15) * 0.5
                
                if row.get('wave_height', 0) > 2:
                    delay_hours += (row['wave_height'] - 2) * 2
                
                if row.get('visibility', 10) < 5:
                    delay_hours += (5 - row['visibility']) * 0.3
                
                # Risk-based additional delay
                if row.get('combined_risk', 0) > risk_threshold:
                    delay_hours += (row['combined_risk'] - risk_threshold) * 10
                
                delays.append(min(delay_hours, 48))  # Cap at 48 hours
            
            return np.array(delays)
            
        except Exception as e:
            logger.error(f"Error creating delay labels: {e}")
            return np.zeros(len(weather_data))
    
    def prepare_full_dataset(self, weather_data, route_data, is_training=True):
        """Complete feature engineering pipeline"""
        try:
            # Merge data
            from ..data_collection.data_cleaner import DataCleaner
            cleaner = DataCleaner()
            merged_data = cleaner.merge_data_sources(weather_data, route_data)
            
            if merged_data.empty:
                logger.warning("No data available for feature engineering")
                return pd.DataFrame(), np.array([])
            
            # Create basic ML features
            basic_features = cleaner.prepare_ml_features(merged_data)
            
            # Create advanced features
            advanced_features = self.create_advanced_features(basic_features)
            
            # Encode categorical features
            encoded_features = self.encode_categorical_features(advanced_features)
            
            # Scale features
            scaled_features = self.scale_features(encoded_features, fit_scaler=is_training)
            
            # Create target variable if training
            if is_training:
                y = self.create_delay_labels(merged_data)
            else:
                y = np.array([])
            
            logger.info(f"Final dataset shape: {scaled_features.shape}")
            return scaled_features, y
            
        except Exception as e:
            logger.error(f"Error in full feature engineering pipeline: {e}")
            return pd.DataFrame(), np.array([])