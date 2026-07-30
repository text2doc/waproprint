from pathlib import Path

from zpl.zpl_utilities import save_zpl_to_file


def test_save_zpl_to_explicit_file(tmp_path):
    target = tmp_path / "nested" / "label.zpl"

    result = save_zpl_to_file("^XA\n^FO20,20^FDTest^FS\n^XZ", target)

    assert result == str(target.resolve())
    assert target.read_text(encoding="utf-8") == "^XA\n^FO20,20^FDTest^FS\n^XZ"


def test_save_binary_zpl_to_temporary_file():
    result = Path(save_zpl_to_file(b"^XA^XZ"))
    try:
        assert result.is_absolute()
        assert result.read_bytes() == b"^XA^XZ"
    finally:
        result.unlink(missing_ok=True)
