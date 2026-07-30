import unittest
import logging
from unittest.mock import patch, Mock, MagicMock
import sys
import os
import tempfile
import shutil

# Import windows mocks first to handle Windows-specific imports
from tests.windows_mocks import *  # noqa: F403, F401

# Now import the actual DocumentProcessor
from lib.DocumentProcessor import DocumentProcessor
from lib.printer import Printer

# Create a mock for the Printer class
class MockPrinter:
    def __init__(self, printer_name=None):
        self.printer_name = printer_name
        self.print_file = MagicMock(return_value=True)
        self.initialize = MagicMock(return_value=True)

# Patch the Printer class in the printer module
@patch('lib.printer.Printer', new=MockPrinter)
class TestDocumentProcessor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create a temporary directory for test files
        cls.test_dir = tempfile.mkdtemp()
        
    @classmethod
    def tearDownClass(cls):
        # Clean up the temporary directory
        shutil.rmtree(cls.test_dir)

    def setUp(self):
        self.mock_db_manager = MagicMock()
        self.processor = DocumentProcessor(
            db_manager=self.mock_db_manager,
            printer_name='test_printer',
            temp_folder=self.test_dir
        )

    @patch.object(DocumentProcessor, 'generate_pdf')
    @patch.object(DocumentProcessor, 'print_pdf')
    def test_process_document(self, mock_print_pdf, mock_generate_pdf):
        mock_generate_pdf.return_value = True
        mock_print_pdf.return_value = True

        test_document = {
            'id': 1,
            'number': 'ZO123456'
        }
        self.mock_db_manager.get_document_items.return_value = [
            {'product_symbol': 'P123', 'quantity': 2, 'unit': 'szt'},
            {'product_symbol': 'P456', 'quantity': 1, 'unit': 'kg'}
        ]

        result = self.processor.process_document(test_document)
        self.assertTrue(result)
        self.mock_db_manager.get_document_items.assert_called_once_with(1)
        mock_generate_pdf.assert_called_once()
        mock_print_pdf.assert_called_once()

    def test_process_document_rejects_duplicate_claim(self):
        self.mock_db_manager.claim_document.return_value = False

        result = self.processor.process_document({'id': 7, 'number': 'ZO7'})

        self.assertFalse(result)
        self.mock_db_manager.get_document_items.assert_not_called()

    def test_process_document_marks_empty_document_failed(self):
        self.mock_db_manager.claim_document.return_value = True
        self.mock_db_manager.get_document_items.return_value = []

        result = self.processor.process_document({'id': 8, 'number': 'ZO8'})

        self.assertFalse(result)
        self.mock_db_manager.mark_print_failed.assert_called_once_with(
            8, 'Document contains no items'
        )

    @patch.object(DocumentProcessor, 'generate_pdf', return_value=True)
    @patch.object(DocumentProcessor, 'print_pdf', return_value=True)
    def test_spooled_document_is_not_retried_when_history_update_fails(
            self, _mock_print_pdf, _mock_generate_pdf):
        self.mock_db_manager.claim_document.return_value = True
        self.mock_db_manager.get_document_items.return_value = [{'product_symbol': 'P1'}]
        self.mock_db_manager.update_print_history.return_value = False

        result = self.processor.process_document({'id': 9, 'number': 'ZO9'})

        self.assertFalse(result)
        self.mock_db_manager.mark_print_failed.assert_not_called()

    @patch('os.path.exists', return_value=True)
    @patch('reportlab.lib.styles.getSampleStyleSheet')
    @patch('lib.DocumentProcessor.SimpleDocTemplate')
    @patch('lib.DocumentProcessor.Paragraph')
    @patch('lib.DocumentProcessor.Spacer')
    @patch('lib.DocumentProcessor.Table')
    def test_generate_pdf(self, mock_table, mock_spacer, mock_paragraph, mock_doc_template, mock_styles, mock_exists):
        # Setup test data
        test_document = {
            'id': 1,
            'number': 'ZO123456',
            'customer_name': 'Test Customer',
            'customer_address': 'Test Address',
            'customer_zipcode': '00-000',
            'customer_city': 'Test City',
            'document_date': '2023-01-01',
            'document_type': 'ZO',
            'document_number': 'ZO123456',
            'operator_id': 'test_user',
            'comment': 'Test comment',
            'client_name': 'Test Client',
            'client_address': 'Test Address',
            'client_postal_code': '00-000',
            'client_city': 'Test City'
        }
        
        test_items = [
            {'product_symbol': 'P123', 'product_name': 'Test Product 1', 'quantity': 2, 'unit': 'szt'},
            {'product_symbol': 'P456', 'product_name': 'Test Product 2', 'quantity': 1, 'unit': 'kg'}
        ]
        
        # Mock the document build process
        mock_doc = MagicMock()
        mock_doc.build.return_value = None
        mock_doc_template.return_value = mock_doc
        
        # Mock styles
        mock_style = MagicMock()
        mock_styles.return_value = {
            'Normal': mock_style,
            'Heading1': mock_style,
            'Heading2': mock_style,
            'BodyText': mock_style
        }
        
        # Create a real temporary file for testing
        output_file = os.path.join(self.test_dir, 'test_output.pdf')
        
        # Call the method with detailed error handling
        try:
            # Print debug info about the test data
            print("\n=== Test Data ===")
            print(f"Test document keys: {test_document.keys()}")
            print(f"Test items: {test_items}")
            print(f"Output file: {output_file}")
            print("================\n")
            
            # Call the method
            result = self.processor.generate_pdf(test_document, test_items, output_file)
            
            # Debug output
            print("\n=== Method Call Result ===")
            print(f"generate_pdf returned: {result}")
            print(f"mock_doc.build.call_count: {mock_doc.build.call_count}")
            print("==========================\n")
            
            # Assertions
            self.assertTrue(result, "generate_pdf should return True on success")
            mock_doc.build.assert_called_once()
            self.assertTrue(os.path.exists(output_file), "Output PDF file should exist")
        except Exception as e:
            # Get detailed exception info
            import traceback
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
            
            print("\n=== Exception Details ===")
            print(''.join(tb_lines))
            print("==========================\n")
            
            logging.error(f"generate_pdf raised an exception: {str(e)}")
            self.fail(f"generate_pdf raised an exception: {str(e)}")
        finally:
            # Clean up the test file if it exists
            if os.path.exists(output_file):
                try:
                    os.unlink(output_file)
                except Exception as e:
                    logging.warning(f"Failed to clean up test file {output_file}: {e}")

    def tearDown(self):
        # Clean up mocks
        self.mock_db_manager.reset_mock()
        if hasattr(self.processor, 'printer'):
            self.processor.printer.print_file.reset_mock()
            for file in os.listdir(self.test_dir):
                os.remove(os.path.join(self.test_dir, file))
            os.rmdir(self.test_dir)


if __name__ == '__main__':
    unittest.main()
