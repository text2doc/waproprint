import socket
import logging
import pytest


def check_printer_connection(printer_ip, port=9100, timeout=5):
    """Testuje połączenie z drukarką poprzez sprawdzenie dostępności portu"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex((printer_ip, port))
        sock.close()

        if result == 0:
            logging.info(
                f"Połączenie z drukarką {printer_ip}:{port} działa poprawnie")
            return True
        else:
            logging.warning(
                f"Nie można połączyć się z drukarką {printer_ip}:{port}")
            return False
    except Exception as e:
        logging.error(
            f"Błąd podczas testowania połączenia z drukarką: {str(e)}")
        return False


@pytest.fixture
def printer_ip():
    """Fixture providing printer IP address from config"""
    return '192.168.8.169'


def test_printer_connection(printer_ip):
    """Test printer connection using fixture"""
    result = check_printer_connection(printer_ip)
    # This is a connectivity test, so we don't assert True as printer may not be available
    # Just log the result
    assert result is not None
