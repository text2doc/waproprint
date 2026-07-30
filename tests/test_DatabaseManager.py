import unittest
import sys
import os
from unittest.mock import patch, Mock, MagicMock

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from lib.DatabaseManager import DatabaseManager

class TestDatabaseManager(unittest.TestCase):
    def setUp(self):
        # Setup a test connection string
        self.connection_string = 'DRIVER={ODBC Driver 17 for SQL Server};SERVER=test;DATABASE=test;UID=test;PWD=test;'
        
        # Patch the pyodbc.connect to return our mock connection
        self.patcher = patch('pyodbc.connect')
        self.mock_connect = self.patcher.start()
        
        # Create a mock connection and cursor
        self.mock_conn = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_conn.cursor.return_value = self.mock_cursor
        self.mock_connect.return_value = self.mock_conn
        
        # Initialize the DatabaseManager with test connection string
        self.db_manager = DatabaseManager(self.connection_string)
        
        # Set up table names
        self.db_manager.table_names = {
            'dokumenty': 'DOKUMENT_MAGAZYNOWY',
            'kontrahenci': 'KONTRAHENT',
            'dokumenty_pozycje': 'POZYCJA_DOKUMENTU_MAGAZYNOWEGO',
            'operatorzy': 'OPERATOR'
        }

    def test_connect_success(self):
        with patch('pyodbc.connect', return_value=self.mock_conn):
            result = self.db_manager.connect()
            
            self.assertTrue(result)
            self.assertEqual(self.db_manager.connection, self.mock_conn)

    def test_connect_failure(self):
        # Save original connection
        original_connection = self.db_manager.connection
        
        try:
            # Set up the mock to raise an exception
            with patch('pyodbc.connect', side_effect=Exception('Connection failed')):
                result = self.db_manager.connect()
                
                # Connection should fail and return False
                self.assertFalse(result)
                # The connection should remain unchanged (None or original mock)
                self.assertEqual(self.db_manager.connection, original_connection)
        finally:
            # Restore original connection
            self.db_manager.connection = original_connection

    def test_close(self):
        # Save the original connection and cursor
        original_connection = self.db_manager.connection
        original_cursor = self.db_manager.cursor
        
        try:
            # Set up mock connection and cursor
            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            self.db_manager.connection = mock_conn
            self.db_manager.cursor = mock_cursor
            
            # Call the close method
            self.db_manager.close()
            
            # Verify close was called on both cursor and connection
            mock_cursor.close.assert_called_once()
            mock_conn.close.assert_called_once()
        finally:
            # Restore the original connection and cursor
            self.db_manager.connection = original_connection
            self.db_manager.cursor = original_cursor

    def test_get_new_documents(self):
        # Mock the cursor to return a row with integer indexing
        # Order: id, typ_dokumentu, numer_pelny, kontrahent_id, nazwa_kontrahenta, 
        #        adres_kontrahenta, kod_pocztowy, miejscowosc, operator_id, komentarz
        mock_row = (1, 'ZO', 'ZO123456', 1, 'Test Client', 'Test Address', 
                    '12-345', 'Test City', 'test_user', 'Test comment')
        
        self.mock_cursor.fetchall.return_value = [mock_row]
        
        # Call the method
        documents = self.db_manager.get_new_documents(['user1', 'user2'])
        
        # Verify the query was executed
        self.mock_cursor.execute.assert_called_once()
        
        # Verify the query contains the expected SQL
        query = self.mock_cursor.execute.call_args[0][0]
        self.assertIn('op.KOD IN (', query)
        
        # User values must be passed separately instead of interpolated into SQL.
        self.assertIn("op.KOD IN (?, ?)", query)
        self.assertEqual(self.mock_cursor.execute.call_args.args[1:], ('user1', 'user2'))
        
        # Verify the results
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]['id'], 1)
        self.assertEqual(documents[0]['type'], 'ZO')
        self.assertEqual(documents[0]['number'], 'ZO123456')
        self.assertEqual(documents[0]['customer_name'], 'Test Client')
        self.assertEqual(documents[0]['customer_address'], 'Test Address')
        self.assertEqual(documents[0]['customer_zipcode'], '12-345')
        self.assertEqual(documents[0]['customer_city'], 'Test City')
        self.assertEqual(documents[0]['operator_id'], 'test_user')
        self.assertEqual(documents[0]['comment'], 'Test comment')

    def test_get_new_documents_no_users(self):
        # Create a mock row that supports both attribute and integer indexing
        mock_row = MagicMock()
        mock_row.id = 1
        mock_row.typ_dokumentu = 'ZO'
        mock_row.numer_pelny = 'ZO123456'
        mock_row.kontrahent_id = 1
        mock_row.nazwa_kontrahenta = 'Test Client'
        mock_row.adres_kontrahenta = 'Test Address'
        mock_row.kod_pocztowy = '12-345'
        mock_row.miejscowosc = 'Test City'
        mock_row.operator_id = 'test_user'
        mock_row.komentarz = 'Test comment'
        
        # Set up the row to support integer indexing
        mock_row.__getitem__.side_effect = lambda i: [
            mock_row.id,  # 0
            mock_row.typ_dokumentu,  # 1
            mock_row.numer_pelny,  # 2
            mock_row.kontrahent_id,  # 3
            mock_row.nazwa_kontrahenta,  # 4
            mock_row.adres_kontrahenta,  # 5
            mock_row.kod_pocztowy,  # 6
            mock_row.miejscowosc,  # 7
            mock_row.operator_id,  # 8
            mock_row.komentarz  # 9
        ][i]
        
        self.mock_cursor.fetchall.return_value = [mock_row]
        
        # Call the method with None for allowed_users
        documents = self.db_manager.get_new_documents(None)
        
        # Verify the query was executed
        self.mock_cursor.execute.assert_called_once()
        
        # Verify the query does not contain user filter
        query = self.mock_cursor.execute.call_args[0][0]
        self.assertNotIn('op.KOD IN (', query)
        
        # Verify the results
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]['id'], 1)
        self.assertEqual(documents[0]['type'], 'ZO')
        self.assertEqual(documents[0]['number'], 'ZO123456')

    def test_get_document_items_details(self):
        # Create a mock row that supports both attribute and integer indexing
        mock_row = MagicMock()
        mock_row.ID_TOWARU = 1
        mock_row.NAZWA = 'Test Product'
        mock_row.KOD = 'P123'
        mock_row.ILOSC = 2.0
        mock_row.JM = 'szt'
        
        # Set up the row to support integer indexing
        mock_row.__getitem__.side_effect = lambda i: [
            mock_row.ID_TOWARU,
            mock_row.NAZWA,
            mock_row.KOD,
            mock_row.ILOSC,
            mock_row.JM
        ][i]
        
        self.mock_cursor.fetchall.return_value = [mock_row]
        
        # Call the method
        items = self.db_manager.get_document_items(123)
        
        # Verify the query was executed with the correct document ID
        self.mock_cursor.execute.assert_called_once()
        query = self.mock_cursor.execute.call_args[0][0]
        self.assertIn('ID_DOK_MAGAZYNOWEGO = ?', query)
        
        # Verify the parameters
        params = self.mock_cursor.execute.call_args[0][1:]
        self.assertEqual(params, (123,))
        
        # Verify the results
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['product_id'], 1)
        self.assertEqual(items[0]['product_name'], 'Test Product')
        self.assertEqual(items[0]['product_symbol'], 'P123')
        self.assertEqual(items[0]['quantity'], 2.0)
        self.assertEqual(items[0]['unit'], 'szt')
        
    def test_get_document_items_empty(self):
        # Test with no items returned
        self.mock_cursor.fetchall.return_value = []
        
        items = self.db_manager.get_document_items(999)
        
        self.mock_cursor.execute.assert_called_once()
        self.assertEqual(len(items), 0)

    def test_get_new_documents_exception(self):
        # Test with execute exception
        self.mock_cursor.execute.side_effect = Exception('Database error')
        
        # Call the method and verify it handles the exception
        with self.assertLogs('lib.DatabaseManager', level='ERROR') as cm:
            documents = self.db_manager.get_new_documents(None)
            self.assertEqual(len(documents), 0)
            self.assertIn('Błąd podczas pobierania nowych dokumentów', cm.output[0])

    def test_claim_document_commits_new_reservation(self):
        self.mock_cursor.rowcount = 1

        result = self.db_manager.claim_document(123, 'user1')

        self.assertTrue(result)
        self.mock_conn.commit.assert_called_once()
        update_call = self.mock_cursor.execute.call_args_list[2]
        self.assertIn("PRINT_STATUS = 'PENDING'", update_call.args[0])
        self.assertEqual(update_call.args[1], ('user1', 123))

    def test_update_print_history_requires_reservation(self):
        self.mock_cursor.rowcount = 0

        result = self.db_manager.update_print_history(123)

        self.assertFalse(result)
        self.mock_conn.rollback.assert_called_once()
        self.assertNotIn(123, self.db_manager.processed_documents)

    def test_update_print_history_finalizes_reservation(self):
        self.mock_cursor.rowcount = 1

        result = self.db_manager.update_print_history(123)

        self.assertTrue(result)
        self.mock_conn.commit.assert_called_once()
        self.assertIn(123, self.db_manager.processed_documents)

    def tearDown(self):
        # Stop the patcher
        self.patcher.stop()

    def test_get_document_items(self):
        mock_cursor = Mock()
        mock_conn = Mock()
        mock_conn.cursor.return_value = mock_cursor
        
        # Mock query results - order: ID_TOWARU, NAZWA, KOD, ILOSC, JM
        mock_cursor.fetchall.return_value = [
            (1, 'Product 1', 'P123', 2, 'szt'),
            (2, 'Product 2', 'P456', 1, 'kg')
        ]
        
        with patch('pyodbc.connect', return_value=mock_conn):
            items = self.db_manager.get_document_items(1)
            
            self.assertEqual(len(items), 2)
            self.assertEqual(items[0]['product_symbol'], 'P123')
            self.assertEqual(items[1]['quantity'], 1)

if __name__ == '__main__':
    unittest.main()


if __name__ == '__main__':
    unittest.main()
