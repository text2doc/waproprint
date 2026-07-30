"""
ZPL (Zebra Programming Language) utilities for generating and processing ZPL code.

This package provides tools for working with ZPL, including conversion from HTML to ZPL,
ZPL to PDF, and direct printing to Zebra label printers.
"""

__version__ = "0.1.0"

from importlib import import_module


_LAZY_EXPORTS = {
    'print_zpl_to_network_printer': ('.network_printer', 'print_zpl_to_network_printer'),
    'list_zpl_files': ('.network_printer', 'list_zpl_files'),
    'print_zpl': ('.zpl_printer', 'print_zpl'),
    'save_zpl_to_file': ('.zpl_printer', 'save_zpl_to_file'),
    'print_html_from_file': ('.zpl_printer', 'print_html_from_file'),
    'HtmlToZplConverter': ('.html_to_zpl', 'HtmlToZplConverter'),
    'convert_zpl_to_image': ('.zpl_to_pdf', 'convert_zpl_to_image'),
    'image_to_pdf': ('.zpl_to_pdf', 'image_to_pdf'),
    'convert_zpl_file_to_pdf': ('.zpl_to_pdf', 'convert_zpl_file_to_pdf'),
    'convert_zpl_string_to_pdf': ('.zpl_to_pdf', 'convert_zpl_string_to_pdf'),
    'print_pdf': ('.zpl_to_pdf', 'print_pdf'),
    'create_label_pdf_direct': ('.zpl_to_pdf', 'create_label_pdf_direct'),
}


def __getattr__(name):
    """Load optional converters only when their public symbol is requested."""
    if name not in _LAZY_EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = _LAZY_EXPORTS[name]
    value = getattr(import_module(module_name, __name__), attribute)
    globals()[name] = value
    return value

# For backward compatibility, create a default converter instance
_html_to_zpl_converter = None


def html_to_zpl(html_content, **kwargs):
    """
    Convert HTML to ZPL using default converter settings.
    This is a convenience function that creates a temporary HtmlToZplConverter instance.
    """
    global _html_to_zpl_converter
    if _html_to_zpl_converter is None:
        converter_class = __getattr__('HtmlToZplConverter')
        _html_to_zpl_converter = converter_class(**kwargs)
    return _html_to_zpl_converter.convert(html_content)


__all__ = [
    'print_zpl_to_network_printer',
    'list_zpl_files',
    'print_zpl',
    'save_zpl_to_file',
    'print_html_from_file',
    'html_to_zpl',
    'HtmlToZplConverter',
    'convert_zpl_to_image',
    'image_to_pdf',
    'convert_zpl_file_to_pdf',
    'convert_zpl_string_to_pdf',
    'print_pdf',
    'create_label_pdf_direct',
]
