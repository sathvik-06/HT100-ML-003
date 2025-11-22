import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import json
from datetime import datetime
import os
from ..utils.logger import logger

class ModelEvaluator:
    def __init__(self):
        self.evaluation_results = {}
        self.plots_dir = "data/models/plots"
        os.makedirs(self.plots_dir, exist_ok=True)
    
    def comprehensive_evaluation(self, model, X_test, y_test, y_pred, feature_importance=None):
        """Perform comprehensive model evaluation"""
        try:
            evaluation = {}
            
            # Basic metrics
            evaluation['basic_metrics'] = self.calculate_basic_metrics(y_test, y_pred)
            
            # Error analysis
            evaluation['error_analysis'] = self.analyze_errors(y_test, y_pred)
            
            # Feature importance
            if feature_importance:
                evaluation['feature_importance'] = feature_importance
            
            # Prediction distribution
            evaluation['prediction_distribution'] = self.analyze_prediction_distribution(y_test, y_pred)
            
            # Save evaluation
            self.evaluation_results = evaluation
            self.save_evaluation_report(evaluation)
            
            # Generate plots
            self.generate_evaluation_plots(y_test, y_pred, feature_importance)
            
            logger.info("Comprehensive model evaluation completed")
            return evaluation
            
        except Exception as e:
            logger.error(f"Error in comprehensive evaluation: {e}")
            return {}
    
    def calculate_basic_metrics(self, y_true, y_pred):
        """Calculate basic regression metrics"""
        try:
            mae = mean_absolute_error(y_true, y_pred)
            mse = mean_squared_error(y_true, y_pred)
            rmse = np.sqrt(mse)
            r2 = r2_score(y_true, y_pred)
            
            # Mean absolute percentage error (avoid division by zero)
            mape = np.mean(np.abs((y_true - y_pred) / np.maximum(np.abs(y_true), 1))) * 100
            
            metrics = {
                'mean_absolute_error': round(mae, 3),
                'mean_squared_error': round(mse, 3),
                'root_mean_squared_error': round(rmse, 3),
                'r2_score': round(r2, 3),
                'mean_absolute_percentage_error': round(mape, 2),
                'explained_variance': round(np.var(y_pred) / np.var(y_true), 3) if np.var(y_true) > 0 else 0
            }
            
            logger.info(f"Model metrics - R²: {r2:.3f}, MAE: {mae:.2f}h, RMSE: {rmse:.2f}h")
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating basic metrics: {e}")
            return {}
    
    def analyze_errors(self, y_true, y_pred):
        """Analyze prediction errors"""
        try:
            errors = y_pred - y_true
            absolute_errors = np.abs(errors)
            
            error_analysis = {
                'mean_error': round(np.mean(errors), 3),
                'std_error': round(np.std(errors), 3),
                'max_absolute_error': round(np.max(absolute_errors), 3),
                'error_skewness': round(float(pd.Series(errors).skew()), 3),
                'error_kurtosis': round(float(pd.Series(errors).kurtosis()), 3),
                'percent_under_predicted': round(np.mean(errors < 0) * 100, 1),
                'percent_over_predicted': round(np.mean(errors > 0) * 100, 1),
                'error_ranges': {
                    '0-1_hours': round(np.mean(absolute_errors <= 1) * 100, 1),
                    '1-3_hours': round(np.mean((absolute_errors > 1) & (absolute_errors <= 3)) * 100, 1),
                    '3-6_hours': round(np.mean((absolute_errors > 3) & (absolute_errors <= 6)) * 100, 1),
                    '6+_hours': round(np.mean(absolute_errors > 6) * 100, 1)
                }
            }
            
            return error_analysis
            
        except Exception as e:
            logger.error(f"Error analyzing errors: {e}")
            return {}
    
    def analyze_prediction_distribution(self, y_true, y_pred):
        """Analyze distribution of predictions vs actuals"""
        try:
            distribution = {
                'actual_stats': {
                    'mean': round(float(np.mean(y_true)), 3),
                    'std': round(float(np.std(y_true)), 3),
                    'min': round(float(np.min(y_true)), 3),
                    'max': round(float(np.max(y_true)), 3)
                },
                'predicted_stats': {
                    'mean': round(float(np.mean(y_pred)), 3),
                    'std': round(float(np.std(y_pred)), 3),
                    'min': round(float(np.min(y_pred)), 3),
                    'max': round(float(np.max(y_pred)), 3)
                },
                'correlation': round(float(np.corrcoef(y_true, y_pred)[0, 1]), 3)
            }
            
            return distribution
            
        except Exception as e:
            logger.error(f"Error analyzing prediction distribution: {e}")
            return {}
    
    def generate_evaluation_plots(self, y_true, y_pred, feature_importance=None):
        """Generate evaluation plots"""
        try:
            plt.style.use('default')
            fig, axes = plt.subplots(2, 2, figsize=(15, 12))
            fig.suptitle('Model Evaluation Plots', fontsize=16, fontweight='bold')
            
            # 1. Actual vs Predicted scatter plot
            axes[0, 0].scatter(y_true, y_pred, alpha=0.6, color='blue')
            max_val = max(np.max(y_true), np.max(y_pred))
            axes[0, 0].plot([0, max_val], [0, max_val], 'r--', alpha=0.8)
            axes[0, 0].set_xlabel('Actual Delay (hours)')
            axes[0, 0].set_ylabel('Predicted Delay (hours)')
            axes[0, 0].set_title('Actual vs Predicted Delays')
            axes[0, 0].grid(True, alpha=0.3)
            
            # 2. Residual plot
            residuals = y_pred - y_true
            axes[0, 1].scatter(y_pred, residuals, alpha=0.6, color='green')
            axes[0, 1].axhline(y=0, color='r', linestyle='--')
            axes[0, 1].set_xlabel('Predicted Delay (hours)')
            axes[0, 1].set_ylabel('Residuals')
            axes[0, 1].set_title('Residual Plot')
            axes[0, 1].grid(True, alpha=0.3)
            
            # 3. Error distribution
            axes[1, 0].hist(residuals, bins=30, alpha=0.7, color='orange', edgecolor='black')
            axes[1, 0].axvline(x=0, color='r', linestyle='--', linewidth=2)
            axes[1, 0].set_xlabel('Prediction Error (hours)')
            axes[1, 0].set_ylabel('Frequency')
            axes[1, 0].set_title('Distribution of Prediction Errors')
            axes[1, 0].grid(True, alpha=0.3)
            
            # 4. Feature importance (if available)
            if feature_importance:
                top_features = dict(sorted(feature_importance.items(), 
                                         key=lambda x: x[1], reverse=True)[:10])
                features = list(top_features.keys())
                importance = list(top_features.values())
                
                y_pos = np.arange(len(features))
                axes[1, 1].barh(y_pos, importance, align='center', alpha=0.7, color='purple')
                axes[1, 1].set_yticks(y_pos)
                axes[1, 1].set_yticklabels(features)
                axes[1, 1].set_xlabel('Importance')
                axes[1, 1].set_title('Top 10 Feature Importance')
            else:
                axes[1, 1].text(0.5, 0.5, 'Feature Importance\nNot Available', 
                               ha='center', va='center', transform=axes[1, 1].transAxes)
                axes[1, 1].set_title('Feature Importance')
            
            plt.tight_layout()
            plot_path = os.path.join(self.plots_dir, f"model_evaluation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
            plt.savefig(plot_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Evaluation plots saved to {plot_path}")
            return plot_path
            
        except Exception as e:
            logger.error(f"Error generating evaluation plots: {e}")
            return None
    
    def save_evaluation_report(self, evaluation, file_path=None):
        """Save evaluation report to JSON"""
        try:
            if file_path is None:
                file_path = f"data/models/evaluation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            # Ensure directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w') as f:
                json.dump(evaluation, f, indent=2)
            
            logger.info(f"Evaluation report saved to {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"Error saving evaluation report: {e}")
            return None
    
    def compare_models(self, models_performance):
        """Compare performance of multiple models"""
        try:
            comparison = {}
            
            for model_name, performance in models_performance.items():
                comparison[model_name] = {
                    'test_r2': performance['test_score'],
                    'train_r2': performance['train_score'],
                    'mae': performance['mae'],
                    'rmse': performance['rmse'],
                    'overfitting_gap': performance['train_score'] - performance['test_score']
                }
            
            # Create comparison DataFrame
            comparison_df = pd.DataFrame(comparison).T
            comparison_df['rank'] = comparison_df['test_r2'].rank(ascending=False)
            
            logger.info("Model comparison completed")
            return comparison_df
            
        except Exception as e:
            logger.error(f"Error comparing models: {e}")
            return pd.DataFrame()
    
    def generate_performance_report(self, evaluation_results, model_name):
        """Generate a human-readable performance report"""
        try:
            report = f"""
# Model Performance Report: {model_name}
Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Overall Performance
- R² Score: {evaluation_results['basic_metrics']['r2_score']}
- Mean Absolute Error: {evaluation_results['basic_metrics']['mean_absolute_error']} hours
- Root Mean Squared Error: {evaluation_results['basic_metrics']['root_mean_squared_error']} hours

## Error Analysis
- Under-prediction: {evaluation_results['error_analysis']['percent_under_predicted']}%
- Over-prediction: {evaluation_results['error_analysis']['percent_over_predicted']}%
- Maximum Absolute Error: {evaluation_results['error_analysis']['max_absolute_error']} hours

## Prediction Accuracy
- Predictions within 1 hour: {evaluation_results['error_analysis']['error_ranges']['0-1_hours']}%
- Predictions within 3 hours: {evaluation_results['error_analysis']['error_ranges']['1-3_hours']}%
- Predictions within 6 hours: {evaluation_results['error_analysis']['error_ranges']['3-6_hours']}%

## Model Reliability
- The model explains {evaluation_results['basic_metrics']['r2_score'] * 100:.1f}% of variance in shipment delays
- Average prediction error: {evaluation_results['basic_metrics']['mean_absolute_error']} hours
- Suitable for operational decision-making: {'Yes' if evaluation_results['basic_metrics']['r2_score'] > 0.7 else 'With caution'}
"""
            
            report_path = f"data/models/performance_report_{model_name}_{datetime.now().strftime('%Y%m%d')}.txt"
            os.makedirs(os.path.dirname(report_path), exist_ok=True)
            
            with open(report_path, 'w') as f:
                f.write(report)
            
            logger.info(f"Performance report saved to {report_path}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return "Error generating performance report"