# FileMind

FileMind — локальний десктопний застосунок для Windows 10/11, що індексує документи (`.pdf`, `.doc`, `.docx`, `.txt`), аналізує вміст, формує опис, виконує авто-категоризацію, пошук та виявлення дублікатів.

## Ключові можливості

- Рекурсивне сканування дисків/папок у фоновому потоці.
- Ігнорування системних/прихованих директорій та файлів.
- Парсинг PDF (PyMuPDF), DOCX (python-docx), DOC (antiword), TXT (charset-normalizer).
- Опис документа з перших змістовних слів після очищення.
- Автоматична категоризація за ключовими словами + ручне редагування.
- SQLite + FTS5 для швидкого повнотекстового пошуку.
- Два режими відображення: таблиця і картки.
- Контекстні дії: відкрити, показати у Провіднику, копіювати шлях, обране, зміна категорії.
- Пошук дублікатів за схемою: групування за розміром → порівняння SHA-256.
- Локальна робота без інтернету, без передачі документів назовні.

## Архітектура

```text
FileMind/
    main.py
    requirements.txt
    README.md
    config.py
    core/
        scanner.py
        parser.py
        classifier.py
        search_engine.py
        duplicate_finder.py
        file_monitor.py
    parsers/
        pdf_parser.py
        docx_parser.py
        doc_parser.py
        txt_parser.py
    database/
        connection.py
        models.py
        repository.py
        migrations.py
    ui/
        main_window.py
        dashboard.py
        sidebar.py
        document_card.py
        document_table.py
        preview_panel.py
        settings_page.py
        scan_dialog.py
    workers/
        scan_worker.py
        indexing_worker.py
    utils/
        file_utils.py
        text_utils.py
        logger.py
    resources/
        icons/
        styles/
    tests/
```

## Встановлення

1. Встановіть Python 3.12+.
2. Для підтримки `.doc` встановіть `antiword` і додайте в `PATH`.
3. Запустіть:
   - `install.bat`

## Запуск

- `start.bat`

Або вручну:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Збірка EXE

- `build.bat`

Готовий файл буде у `dist\FileMind\FileMind.exe`.

## Тести

```bash
pytest -q
```

## Примітки

- Індекс БД та логи зберігаються у `%LOCALAPPDATA%\FileMind`.
- Повний текст можна вимкнути у налаштуваннях (прапорець індексації).
- Ручна категоризація не перезаписується під час повторного сканування.
- Для OCR сканованих PDF встановіть Tesseract OCR і, за потреби, вкажіть шлях до `tesseract.exe` у Налаштуваннях.
