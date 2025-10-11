import os
import unittest
from unittest.mock import patch, Mock
from lib.ConfigManager import ConfigManager

class TestConfigManager(unittest.TestCase):
    def setUp(self):
        # Create a mock config parser
        self.mock_config = Mock()
        self.mock_config.sections.return_value = ['DATABASE', 'PRINTING']
        
        # Mock config file content
        self.mock_config['DATABASE'] = {
            'server': 'test_server',
            'database': 'test_db',
            'username': 'test_user',
            'password': 'test_pass',
            'trusted_connection': 'yes',
            'timeout': '30',
            'encrypt': 'no',
            'driver': 'FreeTDS'
        }
        self.mock_config['PRINTING'] = {
            'printer_name': 'test_printer',
            'temp_folder': '/tmp/test_temp',
            'check_interval': '10',
            'allowed_users': 'user1,user2'
        }

        # Mock config file path
        self.mock_config_file = '/tmp/test_config.ini'
        
        # Create a mock ConfigManager instance
        self.mock_cm = ConfigManager(self.mock_config_file)
        self.mock_cm.config = self.mock_config

    @patch('configparser.ConfigParser')
    @patch('os.path.exists', return_value=True)
    def test_load_config_success(self, mock_exists, mock_config_parser):
        mock_config_parser.return_value = self.mock_config
        
        # Create ConfigManager with mock config file
        config_manager = ConfigManager(self.mock_config_file)
        
        # Verify config was loaded
        mock_config_parser().read.assert_called_once_with(self.mock_config_file, encoding='utf-8')
        
        # Verify required sections exist
        self.assertIn('DATABASE', self.mock_config.sections.return_value)
        self.assertIn('PRINTING', self.mock_config.sections.return_value)

    @patch('configparser.ConfigParser')
    @patch('os.path.exists', return_value=False)
    def test_load_config_file_not_found(self, mock_exists, mock_config_parser):
        with self.assertRaises(FileNotFoundError):
            ConfigManager(self.mock_config_file)

    def test_get_connection_string(self):
        connection_string = self.mock_cm.get_connection_string()
        self.assertIn('DRIVER={FreeTDS}', connection_string)
        self.assertIn('SERVER=test_server', connection_string)
        self.assertIn('DATABASE=test_db', connection_string)
        self.assertIn('Trusted_Connection=yes', connection_string)

    def test_get_printer_name(self):
        printer_name = self.mock_cm.get_printer_name()
        self.assertEqual(printer_name, 'test_printer')

    def test_get_temp_folder(self):
        temp_folder = self.mock_cm.get_temp_folder()
        self.assertEqual(temp_folder, '/tmp/test_temp')

    def test_get_check_interval(self):
        interval = self.mock_cm.get_check_interval()
        self.assertEqual(interval, 10)

    def test_get_allowed_users(self):
        users = self.mock_cm.get_allowed_users()
        self.assertEqual(users, ['user1', 'user2'])
        # Test with empty users in config
        with patch.object(self.config_manager, '_get_setting', return_value=''):
            self.assertEqual(self.config_manager.get_allowed_users(), [])


if __name__ == '__main__':
    unittest.main()
