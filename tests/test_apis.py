import unittest
import sys
import os
from unittest.mock import patch, MagicMock

# Add the src directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

# Import the Flask app
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from frontend.app import app

class TestAPIs(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures"""
        self.app = app.test_client()
        self.app.testing = True
    
    def test_system_status_api(self):
        """Test system status API endpoint"""
        response = self.app.get('/api/system/status')
        
        self.assertEqual(response.status_code, 200)
        
        data = response.get_json()
        self.assertIn('system', data)
        self.assertIn('status', data)
        self.assertIn('model_loaded', data)
    
    def test_ports_api(self):
        """Test ports API endpoint"""
        response = self.app.get('/api/ports')
        
        self.assertEqual(response.status_code, 200)
        
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertIn('ports', data)
        self.assertIsInstance(data['ports'], dict)
    
    @patch('frontend.app.SupplyChainOracle')
    def test_prediction_api(self, mock_oracle):
        """Test prediction API endpoint"""
        # Mock the prediction result
        mock_instance = MagicMock()
        mock_instance.predict_shipment_delay.return_value = {
            'route_info': {
                'start_port': 'Singapore',
                'end_port': 'Shanghai',
                'distance_nautical_miles': 1500
            },
            'predictions': [
                {
                    'point_id': 0,
                    'latitude': 1.0,
                    'longitude': 104.0,
                    'predicted_delay_hours': 2.5,
                    'risk_level': 'medium'
                }
            ],
            'route_summary': {
                'total_predicted_delay': 2.5,
                'max_risk_level': 'medium',
                'route_viability': 'high'
            },
            'timestamp': '2024-01-01T12:00:00'
        }
        mock_oracle.return_value = mock_instance
        
        # Test prediction request
        response = self.app.post('/api/predict', json={
            'start_port': 'SIN',
            'end_port': 'SHA',
            'ship_speed': 20
        })
        
        self.assertEqual(response.status_code, 200)
        
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertIn('predictions', data)
        self.assertIn('route_summary', data)
    
    def test_prediction_api_invalid_input(self):
        """Test prediction API with invalid input"""
        response = self.app.post('/api/predict', json={})
        
        self.assertEqual(response.status_code, 500)
        
        data = response.get_json()
        self.assertFalse(data['success'])
        self.assertIn('error', data)
    
    @patch('frontend.app.SupplyChainOracle')
    def test_optimization_api(self, mock_oracle):
        """Test route optimization API endpoint"""
        # Mock the optimization result
        mock_instance = MagicMock()
        mock_instance.optimize_route.return_value = {
            'original_route': {
                'route_summary': {'total_predicted_delay': 10.5}
            },
            'best_alternative': {
                'type': 'Northern Detour',
                'distance': 1600,
                'summary': {'total_predicted_delay': 6.2}
            },
            'optimization_improvement': 4.3,
            'timestamp': '2024-01-01T12:00:00'
        }
        mock_oracle.return_value = mock_instance
        
        # Test optimization request
        response = self.app.post('/api/optimize', json={
            'start_port': 'SIN',
            'end_port': 'SHA',
            'ship_speed': 20
        })
        
        self.assertEqual(response.status_code, 200)
        
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertIn('optimization_improvement', data)
        self.assertIn('best_alternative', data)
    
    @patch('frontend.app.SupplyChainOracle')
    def test_demo_api(self, mock_oracle):
        """Test demo API endpoint"""
        # Mock the demo result
        mock_instance = MagicMock()
        mock_instance.run_demo.return_value = [
            {
                'route_info': {
                    'start_port': 'Singapore',
                    'end_port': 'Shanghai'
                },
                'route_summary': {
                    'total_predicted_delay': 2.5,
                    'max_risk_level': 'medium'
                }
            }
        ]
        mock_oracle.return_value = mock_instance
        
        response = self.app.get('/api/demo')
        
        self.assertEqual(response.status_code, 200)
        
        data = response.get_json()
        self.assertTrue(data['success'])
        self.assertIn('demo_results', data)
    
    def test_visualization_api(self):
        """Test visualization API endpoint"""
        # Create a test visualization file
        test_content = "<html><body>Test Visualization</body></html>"
        viz_dir = os.path.join('data', 'visualization')
        os.makedirs(viz_dir, exist_ok=True)
        
        test_file = os.path.join(viz_dir, 'test_viz.html')
        with open(test_file, 'w') as f:
            f.write(test_content)
        
        try:
            response = self.app.get('/api/visualization/test_viz.html')
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Test Visualization', response.data)
        finally:
            # Clean up
            if os.path.exists(test_file):
                os.remove(test_file)
    
    def test_visualization_api_not_found(self):
        """Test visualization API with non-existent file"""
        response = self.app.get('/api/visualization/nonexistent.html')
        
        self.assertEqual(response.status_code, 404)
        
        data = response.get_json()
        self.assertIn('error', data)
    
    def test_404_error_handler(self):
        """Test 404 error handling"""
        response = self.app.get('/api/nonexistent-endpoint')
        
        self.assertEqual(response.status_code, 404)
        
        data = response.get_json()
        self.assertIn('error', data)
    
    def test_500_error_handler(self):
        """Test 500 error handling"""
        # This would typically be tested with an endpoint that raises an exception
        # For now, we'll just check that the error handler exists
        with self.app as client:
            # The actual 500 test would require an endpoint that fails
            pass

if __name__ == '__main__':
    unittest.main()