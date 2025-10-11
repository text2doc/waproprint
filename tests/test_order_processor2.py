import unittest
from unittest.mock import patch, Mock
from datetime import datetime
from lib.order_processor2 import process_todays_orders, DatabaseManager, ConfigManager
from lib.file_utils import get_printed_orders


class TestOrderProcessor2(unittest.TestCase):
    def setUp(self):
        self.connection = Mock()
        self.mock_db_manager = Mock()
        self.mock_db_manager.connection = self.connection
        self.mock_db_manager.connect.return_value = True

    def test_process_todays_orders(self):
        # Mock database query results
        mock_cursor = Mock()
        mock_cursor.fetchall.return_value = ['ZO123456']
        self.connection.cursor.return_value = mock_cursor

        # Mock printed orders
        mock_get_printed_orders = Mock(return_value={'ZO123456'})
        with patch('lib.order_processor2.get_printed_orders', mock_get_printed_orders):
            # Test generator output
            results = list(process_todays_orders(self.mock_db_manager, {'ZO123456'}))
            
            # Verify results
            self.assertEqual(len(results), 0)  # Should be 0 since order is already printed
            
            # Verify database calls
            mock_cursor.execute.assert_called_once()

    def test_process_todays_orders_new_order(self):
        # Mock database query results
        mock_cursor = Mock()
        mock_cursor.fetchall.return_value = ['ZO123456']
        self.connection.cursor.return_value = mock_cursor

        # Mock order data
        mock_order_data = Mock()
        mock_order_data.return_value = {
            'id': 1,
            'typ_dokumentu': 'ZO',
            'numer_dokumentu': 'ZO123456',
            'data_dokumentu': datetime.now(),
            'klient_id': 1,
            'klient_nazwa': 'Test Client',
            'klient_adres': 'Test Address',
            'klient_kod_pocztowy': '12-345',
            'klient_miasto': 'Test City',
            'operator_id': 'test_user',
            'komentarz': 'Test comment'
        }

        # Mock printed orders
        mock_get_printed_orders = Mock(return_value=set())
        with patch('lib.order_processor2.get_printed_orders', mock_get_printed_orders), \
             patch('lib.order_processor2.get_order_by_number', mock_order_data), \
             patch('lib.order_processor2.save_order_to_json', return_value='test.json'), \
             patch('lib.order_processor2.generate_html_for_order', return_value='<html>Test</html>'):

            # Test generator output
            results = list(process_todays_orders(self.mock_db_manager, set()))
            
            # Verify results
            self.assertEqual(len(results), 1)
            order_number, html_content = results[0]
            self.assertEqual(order_number, 'ZO123456')
            self.assertIn('ZO123456', html_content)
            
            # Verify database calls
            mock_cursor.execute.assert_called_once()

    @patch('lib.order_processor2.DatabaseManager')
    @patch('lib.order_processor2.process_todays_orders')
    @patch('lib.order_processor2.get_zo_html_dir')
    @patch('lib.order_processor2.get_path_order')
    @patch('builtins.open')
    def test_main_function(self, mock_open, mock_get_path_order, mock_get_zo_html_dir, mock_process_todays_orders, mock_db_manager):
        # Setup mocks
        mock_config = Mock()
        mock_config.get_connection_string.return_value = 'test_connection_string'
        
        mock_db = mock_db_manager.return_value
        mock_db.connect.return_value = True
        
        mock_process_todays_orders.return_value = [('ZO123456', '<html>Test</html>')]
        
        mock_get_zo_html_dir.return_value = '/test/html'
        mock_get_path_order.return_value = '/test/html/ZO123456.html'
        
        mock_file = Mock()
        mock_open.return_value.__enter__.return_value = mock_file
        
        # Test main function
        with patch('lib.order_processor2.ConfigManager', return_value=mock_config):
            from lib.order_processor2 import main
            main()
            
            # Verify file operations
            mock_open.assert_called_once_with('/test/html/ZO123456.html', 'w', encoding='utf-8')
            mock_file.write.assert_called_once_with('<html>Test</html>')
            
            # Verify database operations
            mock_db.connect.assert_called_once()
            mock_db.close.assert_called_once()

if __name__ == '__main__':
    unittest.main()
