"""Mock Windows-specific modules for testing on non-Windows platforms."""
import sys
from unittest.mock import MagicMock

# Only mock on non-Windows platforms
if not sys.platform.startswith('win'):
    # Create mock modules
    mock_modules = {
        'win32print': MagicMock(),
        'win32api': MagicMock(),
        'win32con': MagicMock(),
        'pythoncom': MagicMock(),
        'pywintypes': MagicMock(),
    }
    
    # Add to sys.modules
    for name, mock in mock_modules.items():
        sys.modules[name] = mock
        
    # Also add to builtins for direct imports
    import builtins
    builtins.win32print = mock_modules['win32print']
    builtins.win32api = mock_modules['win32api']
    builtins.win32con = mock_modules['win32con']
    builtins.pythoncom = mock_modules['pythoncom']
    builtins.pywintypes = mock_modules['pywintypes']
