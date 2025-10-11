import os
import sys
import unittest
from unittest.mock import MagicMock, patch, call

# Import windows mocks first to handle Windows-specific imports
from tests.windows_mocks import *  # noqa: F403, F401

# Now import the actual MonitorService, ConfigManager and DatabaseManager
from lib.MonitorService import MonitorService
from lib.ConfigManager import ConfigManager
from lib.DatabaseManager import DatabaseManager

# Mock the DatabaseManager and DocumentProcessor
class MockDatabaseManager:
    def __init__(self, connection_string):
        self.connection_string = connection_string
        self.get_new_documents = MagicMock()
        self.test_connection = MagicMock(return_value=True)
        self.update_print_history = MagicMock()

class MockDocumentProcessor:
    def __init__(self, db_manager, printer_name, temp_folder):
        self.db_manager = db_manager
        self.printer_name = printer_name
        self.temp_folder = temp_folder
        self.process_document = MagicMock(return_value=True)

class TestMonitorService(unittest.TestCase):
    @patch('lib.MonitorService.ConfigManager')
    def setUp(self, mock_config_manager_cls):
        # Create a mock config manager
        self.mock_config_manager = MagicMock(spec=ConfigManager)
        self.mock_config_manager.get_connection_string.return_value = 'test_connection_string'
        self.mock_config_manager.get_thermal_printer_name.return_value = 'test_printer'
        self.mock_config_manager.get_temp_folder.return_value = '/tmp/test_monitor'
        self.mock_config_manager.get_check_interval.return_value = 10
        self.mock_config_manager.get_allowed_users.return_value = ['user1', 'user2']
        
        # Make the ConfigManager constructor return our mock
        mock_config_manager_cls.return_value = self.mock_config_manager
        
        # Create the monitor service - it creates its own ConfigManager internally
        # We need to patch the initialization to avoid calling real database
        with patch('lib.MonitorService.DatabaseManager', MockDatabaseManager), \
             patch('lib.MonitorService.DocumentProcessor', MockDocumentProcessor):
            self.monitor_service = MonitorService()

        # Replace the real db_manager and document_processor with mocks for testing
        self.monitor_service.db_manager = MockDatabaseManager('test_connection_string')
        self.monitor_service.document_processor = MockDocumentProcessor(
            self.monitor_service.db_manager, 'test_printer', '/tmp/test_monitor')
        
        # Set test values
        self.monitor_service.check_interval = 10
        self.monitor_service.allowed_users = ['user1', 'user2']
        self.monitor_service.running = False
        
        # Create test directory
        os.makedirs('/tmp/test_monitor', exist_ok=True)

    def tearDown(self):
        # Clean up test directory
        import shutil
        if os.path.exists('/tmp/test_monitor'):
            shutil.rmtree('/tmp/test_monitor')

    @patch('lib.MonitorService.DatabaseManager', MockDatabaseManager)
    @patch('lib.MonitorService.DocumentProcessor', MockDocumentProcessor)
    def test_initialize(self):
        # Reset call counts since __init__ already called initialize()
        self.mock_config_manager.get_connection_string.reset_mock()
        self.mock_config_manager.get_thermal_printer_name.reset_mock()
        self.mock_config_manager.get_temp_folder.reset_mock()
        self.mock_config_manager.get_check_interval.reset_mock()
        self.mock_config_manager.get_allowed_users.reset_mock()
        
        # Test initialization
        self.monitor_service.initialize()
        
        # Verify config manager was used correctly
        self.mock_config_manager.get_connection_string.assert_called_once()
        self.mock_config_manager.get_thermal_printer_name.assert_called_once()
        self.mock_config_manager.get_temp_folder.assert_called_once()
        self.mock_config_manager.get_check_interval.assert_called_once()
        self.mock_config_manager.get_allowed_users.assert_called_once()
        
        # Verify services were initialized
        self.assertIsInstance(self.monitor_service.db_manager, MockDatabaseManager)
        self.assertIsInstance(self.monitor_service.document_processor, MockDocumentProcessor)
        self.assertEqual(self.monitor_service.check_interval, 10)

    @patch('lib.MonitorService.DatabaseManager', MockDatabaseManager)
    @patch('lib.MonitorService.DocumentProcessor', MockDocumentProcessor)
    def test_check_for_new_documents(self):
        # Setup
        self.monitor_service.initialize()
        
        # Mock database response
        test_document = {
            'id': 1,
            'number': 'ZO123456',
            'client_name': 'Test Client',
            'items': [
                {'product_symbol': 'P123', 'quantity': 2, 'unit': 'szt'},
                {'product_symbol': 'P456', 'quantity': 1, 'unit': 'kg'}
            ]
        }
        self.monitor_service.db_manager.get_new_documents.return_value = [test_document]
        
        # Run the test
        self.monitor_service.check_for_new_documents()
        
        # Verify the document processor was called
        self.monitor_service.document_processor.process_document.assert_called_once_with(test_document)

    @patch.object(MonitorService, 'run_monitoring_loop')
    @patch.object(MonitorService, 'log_startup_info')
    @patch.object(DatabaseManager, 'test_connection', return_value=True)
    @patch.object(DatabaseManager, 'update_print_history')
    def test_run_success(self, mock_update_history, mock_test_connection, mock_log_startup, mock_run_loop):
        """Test that run() starts the service successfully"""
        # Setup
        self.monitor_service.running = False
        
        # Run the method
        result = self.monitor_service.run()
        
        # Verify results
        self.assertTrue(result)
        self.assertTrue(self.monitor_service.running)
        mock_test_connection.assert_called_once()
        mock_log_startup.assert_called_once()
        mock_update_history.assert_called_once_with(None)
        mock_run_loop.assert_called_once()
        
    @patch.object(MonitorService, 'log_startup_info')
    @patch.object(DatabaseManager, 'test_connection', return_value=False)
    def test_run_connection_failure(self, mock_test_connection, mock_log_startup):
        """Test that run() handles database connection failure"""
        # Setup
        self.monitor_service.running = False
        
        # Run the method
        result = self.monitor_service.run()
        
        # Verify results
        self.assertFalse(result)
        self.assertFalse(self.monitor_service.running)
        mock_test_connection.assert_called_once()
        mock_log_startup.assert_not_called()
        
    @patch('time.sleep')
    @patch.object(MonitorService, 'check_for_new_documents')
    def test_run_monitoring_loop(self, mock_check_docs, mock_sleep):
        """Test the main monitoring loop"""
        # Setup
        self.monitor_service.check_interval = 5
        self.monitor_service.running = True
        
        # Configure side effect to stop the loop after 3 iterations
        mock_check_docs.side_effect = lambda: (
            None if mock_check_docs.call_count < 3 
            else setattr(self.monitor_service, 'running', False)
        )
        
        # Run the method
        self.monitor_service.run_monitoring_loop()
        
        # Verify results
        self.assertEqual(mock_check_docs.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 3)  # Should sleep after each check
        mock_sleep.assert_called_with(5)

if __name__ == '__main__':
    unittest.main()
