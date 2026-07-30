import os
import unittest
from unittest.mock import patch, Mock, MagicMock
from lib.ConfigManager import ConfigManager
import configparser

class TestConfigManager(unittest.TestCase):
    def setUp(self):
        # Create a real ConfigParser instance for proper mocking
        self.mock_config = MagicMock(spec=configparser.ConfigParser)
        
        # Mock sections
        self.mock_config.sections.return_value = ['DATABASE', 'PRINTING', 'USERS']
        self.mock_config.__contains__ = Mock(side_effect=lambda x: x in ['DATABASE', 'PRINTING', 'USERS'])
        
        # Mock DATABASE section access
        database_section = MagicMock()
        database_section.__getitem__ = Mock(side_effect=lambda k: {
            'server': 'test_server',
            'database': 'test_db',
            'username': 'test_user',
            'password': 'test_pass',
            'trusted_connection': 'yes',
            'timeout': '30',
            'encrypt': 'no',
            'driver': 'FreeTDS'
        }[k])
        database_section.get = Mock(side_effect=lambda k, fallback=None: {
            'timeout': '30',
            'encrypt': 'no',
            'driver': 'FreeTDS'
        }.get(k, fallback))
        database_section.getboolean = Mock(side_effect=lambda k, fallback=False: k == 'trusted_connection')
        
        # Mock PRINTING section access
        printing_section = MagicMock()
        printing_section.__getitem__ = Mock(side_effect=lambda k: {
            'printer_name': 'test_printer',
            'temp_folder': '/tmp/test_temp',
            'check_interval': '10'
        }[k])
        printing_section.getint = Mock(side_effect=lambda k, fallback=5: 10 if k == 'check_interval' else fallback)
        
        # Mock USERS section access
        users_section = MagicMock()
        users_section.__getitem__ = Mock(side_effect=lambda k: 'user1,user2' if k == 'allowed_users' else '')
        
        # Set up __getitem__ for the config object
        self.mock_config.__getitem__ = Mock(side_effect=lambda k: {
            'DATABASE': database_section,
            'PRINTING': printing_section,
            'USERS': users_section
        }[k])

        # Mock config file path
        self.mock_config_file = '/tmp/test_config.ini'
        
        # Create a mock ConfigManager instance with patched config
        with patch('os.path.exists', return_value=True):
            self.mock_cm = ConfigManager.__new__(ConfigManager)
            self.mock_cm.config_file = self.mock_config_file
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

    def test_thermal_printer_falls_back_to_default_printer(self):
        printing = self.mock_config['PRINTING']
        printing.get = Mock(
            side_effect=lambda key, fallback='': fallback if key == 'thermal_printer_name' else 'test_printer'
        )
        self.assertEqual(self.mock_cm.get_thermal_printer_name(), 'test_printer')

    def test_get_temp_folder(self):
        temp_folder = self.mock_cm.get_temp_folder()
        self.assertEqual(temp_folder, '/tmp/test_temp')

    def test_get_check_interval(self):
        interval = self.mock_cm.get_check_interval()
        self.assertEqual(interval, 10)

    def test_get_allowed_users(self):
        users = self.mock_cm.get_allowed_users()
        self.assertEqual(users, ['user1', 'user2'])


if __name__ == '__main__':
    unittest.main()
