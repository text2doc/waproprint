"""Test-only compatibility shims for optional system dependencies."""

import sys
from types import ModuleType
from unittest.mock import MagicMock


try:
    import pyodbc  # noqa: F401
except ImportError:
    pyodbc_mock = ModuleType("pyodbc")
    pyodbc_mock.Error = RuntimeError
    pyodbc_mock.connect = MagicMock(name="pyodbc.connect")
    pyodbc_mock.drivers = MagicMock(return_value=[])
    sys.modules["pyodbc"] = pyodbc_mock
