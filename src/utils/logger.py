"""
Logging configuration for Supply Chain Oracle
"""

import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Optional, Dict, Any
import json

class CustomLogger:
    """
    Custom logger for Supply Chain Oracle application
    """
    
    def __init__(self, name: str = "SupplyChainOracle", log_level: str = "INFO", log_dir: str = "logs"):
        self.name = name
        self.log_level = getattr(logging, log_level.upper())
        self.log_dir = log_dir
        self.logger = None
        self.setup_logger()
    
    def setup_logger(self) -> None:
        """
        Setup logger with file and console handlers
        """
        # Create logs directory if it doesn't exist
        os.makedirs(self.log_dir, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(self.name)
        self.logger.setLevel(self.log_level)
        
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        console_handler.setFormatter(formatter)
        
        # File handler (rotating by size)
        log_file = os.path.join(self.log_dir, f"{self.name.lower()}.log")
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(self.log_level)
        file_handler.setFormatter(formatter)
        
        # Error file handler (only errors)
        error_log_file = os.path.join(self.log_dir, f"{self.name.lower()}_errors.log")
        error_handler = RotatingFileHandler(
            error_log_file,
            maxBytes=5*1024*1024,  # 5MB
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        
        # Add handlers to logger
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
        self.logger.addHandler(error_handler)
    
    def get_logger(self) -> logging.Logger:
        """
        Get configured logger instance
        """
        return self.logger
    
    def log_prediction(self, route: str, delay: float, risk: str, confidence: float, **kwargs) -> None:
        """
        Log prediction results
        """
        prediction_data = {
            "timestamp": datetime.now().isoformat(),
            "route": route,
            "predicted_delay": delay,
            "risk_level": risk,
            "confidence": confidence,
            **kwargs
        }
        
        self.logger.info(
            f"PREDICTION - Route: {route}, Delay: {delay:.2f}h, Risk: {risk}, Confidence: {confidence:.2f}",
            extra={"prediction_data": prediction_data}
        )
    
    def log_api_call(self, endpoint: str, method: str, status: str, duration: float, **kwargs) -> None:
        """
        Log API call details
        """
        api_data = {
            "timestamp": datetime.now().isoformat(),
            "endpoint": endpoint,
            "method": method,
            "status": status,
            "duration_ms": duration * 1000,
            **kwargs
        }
        
        level = logging.INFO if status == "success" else logging.WARNING
        self.logger.log(
            level,
            f"API_CALL - {method} {endpoint} - Status: {status} - Duration: {duration:.3f}s",
            extra={"api_data": api_data}
        )
    
    def log_error(self, error_type: str, message: str, details: Dict = None) -> None:
        """
        Log error with details
        """
        error_data = {
            "timestamp": datetime.now().isoformat(),
            "error_type": error_type,
            "message": message,
            "details": details or {}
        }
        
        self.logger.error(
            f"ERROR - {error_type}: {message}",
            extra={"error_data": error_data},
            exc_info=True
        )
    
    def log_model_training(self, model_name: str, metrics: Dict, training_time: float = None) -> None:
        """
        Log model training results
        """
        training_data = {
            "timestamp": datetime.now().isoformat(),
            "model_name": model_name,
            "metrics": metrics,
            "training_time": training_time
        }
        
        self.logger.info(
            f"MODEL_TRAINING - {model_name} - R²: {metrics.get('r2_score', 'N/A'):.3f}, "
            f"MAE: {metrics.get('mae', 'N/A'):.2f}h",
            extra={"training_data": training_data}
        )
    
    def log_weather_data(self, location: str, data_points: int, source: str = "API") -> None:
        """
        Log weather data collection
        """
        self.logger.info(
            f"WEATHER_DATA - Location: {location}, Points: {data_points}, Source: {source}"
        )
    
    def log_route_optimization(self, original_delay: float, optimized_delay: float, improvement: float) -> None:
        """
        Log route optimization results
        """
        optimization_data = {
            "timestamp": datetime.now().isoformat(),
            "original_delay": original_delay,
            "optimized_delay": optimized_delay,
            "improvement": improvement
        }
        
        self.logger.info(
            f"ROUTE_OPTIMIZATION - Improvement: {improvement:.2f}h "
            f"({improvement/original_delay*100:.1f}%) - {original_delay:.2f}h -> {optimized_delay:.2f}h",
            extra={"optimization_data": optimization_data}
        )
    
    def log_system_operation(self, operation: str, status: str, details: str = "") -> None:
        """
        Log system operations
        """
        self.logger.info(
            f"SYSTEM_OP - {operation} - Status: {status} - {details}"
        )

def setup_application_logger(log_dir: str = "logs", level: str = "INFO") -> logging.Logger:
    """
    Setup application-wide logger
    """
    logger = CustomLogger("SupplyChainOracle", level, log_dir)
    return logger.get_logger()

# Global logger instance
logger = setup_application_logger()

def get_module_logger(module_name: str) -> logging.Logger:
    """
    Get logger for specific module
    """
    return logging.getLogger(f"SupplyChainOracle.{module_name}")

class PredictionLogger:
    """
    Specialized logger for prediction operations
    """
    
    def __init__(self):
        self.logger = get_module_logger("predictions")
    
    def log_prediction_request(self, start_port: str, end_port: str, ship_speed: float) -> None:
        """
        Log prediction request
        """
        self.logger.info(
            f"PREDICTION_REQUEST - {start_port}->{end_port} at {ship_speed} knots"
        )
    
    def log_prediction_completion(self, route: str, total_delay: float, risk_level: str) -> None:
        """
        Log prediction completion
        """
        self.logger.info(
            f"PREDICTION_COMPLETE - Route: {route}, Total Delay: {total_delay:.2f}h, Risk: {risk_level}"
        )

class PerformanceLogger:
    """
    Specialized logger for performance metrics
    """
    
    def __init__(self):
        self.logger = get_module_logger("performance")
    
    def log_response_time(self, operation: str, response_time: float) -> None:
        """
        Log operation response time
        """
        self.logger.info(
            f"PERFORMANCE - {operation} - Response Time: {response_time:.3f}s"
        )
    
    def log_memory_usage(self, memory_mb: float) -> None:
        """
        Log memory usage
        """
        self.logger.info(
            f"PERFORMANCE - Memory Usage: {memory_mb:.1f} MB"
        )

# Create specialized loggers
prediction_logger = PredictionLogger()
performance_logger = PerformanceLogger()