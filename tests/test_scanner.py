from pathlib import Path

from core.scanner import FileScanner


def test_should_include_file_extensions(tmp_path: Path):
    scanner = FileScanner()

    f_pdf = tmp_path / "a.pdf"
    f_pdf.write_text("x", encoding="utf-8")
    assert scanner.should_include_file(f_pdf)

    f_png = tmp_path / "a.png"
    f_png.write_text("x", encoding="utf-8")
    assert not scanner.should_include_file(f_png)
