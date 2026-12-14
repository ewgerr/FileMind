from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from openpyxl import Workbook

from config import LIGHT_THEME, PAGE_SIZE
from core.ai_assistant import LocalAIAssistant
from core.duplicate_finder import DuplicateFinder
from core.scanner import FileScanner
from database.repository import Repository
from ui.chat_page import ChatPage
from ui.dashboard import DashboardPage
from ui.document_card import DocumentCard
from ui.document_table import DocumentTable
from ui.preview_panel import PreviewPanel
from ui.scan_dialog import ScanDialog
from ui.settings_page import SettingsPage
from ui.sidebar import Sidebar
from ui.timeline_page import TimelinePage
from utils.logger import get_logger
from workers.scan_worker import ScanWorker


class MainWindow(QMainWindow):
    def __init__(self, repository: Repository):
        super().__init__()
        self.repository = repository
        self.ai = LocalAIAssistant(repository)
        self.log = get_logger("main-window")
        self.current_offset = 0
        self.current_extension: str | None = None
        self.current_category_id: int | None = None
        self.current_favorites = False
        self.current_duplicates = False
        self.current_search = ""
        self.current_sort = "modified_at"
        self.current_order = "DESC"
        self.current_path_prefix: str | None = None
        self.current_min_size: int | None = None
        self.current_max_size: int | None = None
        self.current_created_from: str | None = None
        self.current_created_to: str | None = None
        self.current_modified_from: str | None = None
        self.current_modified_to: str | None = None
        self.current_view_mode = "table"
        self.scan_worker: ScanWorker | None = None
        self.scan_dialog: ScanDialog | None = None
        self.duplicate_groups_data: list[dict] = []
        self.duplicate_files_data: list[dict] = []

        self.setWindowTitle("FileMind")
        self.resize(1500, 900)

        self._create_layout()
        self._create_menu()
        self._load_settings()
        self._apply_responsive_geometry()
        self.refresh_all()

    def _apply_responsive_geometry(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        rect = screen.availableGeometry()
        w = max(1200, int(rect.width() * 0.88))
        h = max(760, int(rect.height() * 0.88))
        self.resize(min(w, rect.width()), min(h, rect.height()))
        self.move(rect.center() - self.rect().center())

    def _create_layout(self) -> None:
        wrapper = QWidget()
        root = QHBoxLayout(wrapper)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        self.sidebar = Sidebar()
        self.sidebar.setMinimumWidth(200)
        self.sidebar.setMaximumWidth(280)
        self.sidebar.page_changed.connect(self._on_page_changed)

        center = QWidget()
        center_layout = QVBoxLayout(center)

        top_bar = QHBoxLayout()
        title = QLabel("FileMind")
        title.setStyleSheet("font-size: 15pt; font-weight: 700;")
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Глобальний пошук за назвою, вмістом, шляхом, категорією, тегами...")
        self.search_input.textChanged.connect(self._on_search)

        self.scan_button = QPushButton("Запустити сканування")
        self.scan_button.setObjectName("accent")
        self.scan_button.clicked.connect(self._start_scan)

        self.select_roots_btn = QPushButton("Джерела сканування")
        self.select_roots_btn.clicked.connect(self._select_scan_roots)

        self.export_btn = QPushButton("Експорт в Excel")
        self.export_btn.clicked.connect(self._export_to_excel)

        top_bar.addWidget(title)
        top_bar.addWidget(self.search_input)
        top_bar.addWidget(self.select_roots_btn)
        top_bar.addWidget(self.export_btn)
        top_bar.addWidget(self.scan_button)

        self.pages = QStackedWidget()

        self.dashboard_page = DashboardPage()
        self.documents_page = self._build_documents_page()
        self.duplicates_page = self._build_duplicates_page()
        self.timeline_page = TimelinePage()
        self.categories_page = self._build_categories_page()
        self.chat_page = ChatPage()
        self.settings_page = SettingsPage()

        self.settings_page.clear_index_requested.connect(self._clear_index)
        self.settings_page.theme_changed.connect(self._apply_theme)
        self.settings_page.fulltext_changed.connect(self._toggle_fulltext)
        self.settings_page.tesseract_path_changed.connect(self._set_tesseract_path)
        self.settings_page.tesseract_check_requested.connect(self._check_tesseract)
        self.chat_page.ask_requested.connect(self._ask_ai_chat)

        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.documents_page)
        self.pages.addWidget(self.duplicates_page)
        self.pages.addWidget(self.timeline_page)
        self.pages.addWidget(self.categories_page)
        self.pages.addWidget(self.chat_page)
        self.pages.addWidget(self.settings_page)

        center_layout.addLayout(top_bar)
        center_layout.addWidget(self.pages)

        root.addWidget(self.sidebar)
        root.addWidget(center)
        self.setCentralWidget(wrapper)

    def _build_documents_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        filters = QHBoxLayout()

        self.type_filter = QComboBox()
        self.type_filter.addItem("Усі типи", None)
        self.type_filter.addItem("PDF", ".pdf")
        self.type_filter.addItem("Word", "word")
        self.type_filter.addItem("TXT", ".txt")
        self.type_filter.currentIndexChanged.connect(self._on_filters_changed)

        self.category_filter = QComboBox()
        self.category_filter.addItem("Усі категорії", None)
        self.category_filter.currentIndexChanged.connect(self._on_filters_changed)

        self.sort_filter = QComboBox()
        self.sort_filter.addItem("Зміна (новіші)", ("modified_at", "DESC"))
        self.sort_filter.addItem("Зміна (старіші)", ("modified_at", "ASC"))
        self.sort_filter.addItem("Назва A-Z", ("file_name", "ASC"))
        self.sort_filter.addItem("Назва Z-A", ("file_name", "DESC"))
        self.sort_filter.addItem("Розмір ↑", ("size", "ASC"))
        self.sort_filter.addItem("Розмір ↓", ("size", "DESC"))
        self.sort_filter.currentIndexChanged.connect(self._on_filters_changed)

        self.disk_filter = QComboBox()
        self.disk_filter.addItem("Усі диски", None)
        self.disk_filter.currentIndexChanged.connect(self._on_filters_changed)

        self.folder_filter = QLineEdit()
        self.folder_filter.setPlaceholderText("Фільтр за папкою, напр. C:/Users/Lenovo/Documents")
        self.folder_filter.textChanged.connect(self._on_filters_changed)

        self.min_size_spin = QSpinBox()
        self.min_size_spin.setRange(0, 10_000_000)
        self.min_size_spin.setSuffix(" KB")
        self.min_size_spin.valueChanged.connect(self._on_filters_changed)

        self.max_size_spin = QSpinBox()
        self.max_size_spin.setRange(0, 10_000_000)
        self.max_size_spin.setSuffix(" KB")
        self.max_size_spin.valueChanged.connect(self._on_filters_changed)

        self.created_from_date = QDateEdit()
        self.created_from_date.setCalendarPopup(True)
        self.created_from_date.setMinimumDate(QDate(1900, 1, 1))
        self.created_from_date.setDate(QDate(1900, 1, 1))
        self.created_from_date.setSpecialValueText("Створено від")
        self.created_from_date.dateChanged.connect(self._on_filters_changed)

        self.modified_from_date = QDateEdit()
        self.modified_from_date.setCalendarPopup(True)
        self.modified_from_date.setMinimumDate(QDate(1900, 1, 1))
        self.modified_from_date.setDate(QDate(1900, 1, 1))
        self.modified_from_date.setSpecialValueText("Змінено від")
        self.modified_from_date.dateChanged.connect(self._on_filters_changed)

        self.view_mode = QComboBox()
        self.view_mode.addItem("Таблиця", "table")
        self.view_mode.addItem("Картки", "cards")
        self.view_mode.currentIndexChanged.connect(self._on_view_changed)

        filters.addWidget(QLabel("Тип:"))
        filters.addWidget(self.type_filter)
        filters.addWidget(QLabel("Категорія:"))
        filters.addWidget(self.category_filter)
        filters.addWidget(QLabel("Сортування:"))
        filters.addWidget(self.sort_filter)
        filters.addWidget(QLabel("Диск:"))
        filters.addWidget(self.disk_filter)
        filters.addWidget(self.folder_filter)
        filters.addWidget(QLabel("Розмір від:"))
        filters.addWidget(self.min_size_spin)
        filters.addWidget(QLabel("до:"))
        filters.addWidget(self.max_size_spin)
        filters.addWidget(self.created_from_date)
        filters.addWidget(self.modified_from_date)
        filters.addWidget(QLabel("Режим:"))
        filters.addWidget(self.view_mode)

        self.table = DocumentTable()
        self._bind_doc_actions(self.table)

        self.cards_container = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.addStretch(1)

        self.cards_scroll = QScrollArea()
        self.cards_scroll.setWidgetResizable(True)
        self.cards_scroll.setWidget(self.cards_container)

        self.preview = PreviewPanel()

        self.docs_stack = QStackedWidget()
        self.docs_stack.addWidget(self.table)
        self.docs_stack.addWidget(self.cards_scroll)

        split = QSplitter()
        split.addWidget(self.docs_stack)
        split.addWidget(self.preview)
        split.setSizes([1000, 450])
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)

        pager = QHBoxLayout()
        self.prev_btn = QPushButton("← Попередня")
        self.next_btn = QPushButton("Наступна →")
        self.page_info = QLabel("Сторінка 1")
        self.prev_btn.clicked.connect(self._prev_page)
        self.next_btn.clicked.connect(self._next_page)

        pager.addWidget(self.prev_btn)
        pager.addWidget(self.next_btn)
        pager.addWidget(self.page_info)
        pager.addStretch(1)

        layout.addLayout(filters)
        layout.addWidget(split)
        layout.addLayout(pager)

        return page

    def _build_duplicates_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        hint = QLabel("Оберіть групу дубліката, щоб побачити всі файли. Видалення виконується вручну та лише після підтвердження.")
        hint.setStyleSheet("color: #94A3B8;")
        layout.addWidget(hint)

        self.duplicates_table = QTableWidget(0, 4)
        self.duplicates_table.setHorizontalHeaderLabels(["SHA-256", "Кількість", "Розмір файлу", "Потенційно зайнято"])
        self.duplicates_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.duplicates_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.duplicates_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.duplicates_table.itemSelectionChanged.connect(self._on_duplicate_group_selected)

        self.duplicate_files_table = QTableWidget(0, 4)
        self.duplicate_files_table.setHorizontalHeaderLabels(["ID", "Назва", "Шлях", "Розмір"])
        self.duplicate_files_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.duplicate_files_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.duplicate_files_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.duplicate_files_table.cellDoubleClicked.connect(self._open_selected_duplicate)

        actions = QHBoxLayout()
        self.dup_open_btn = QPushButton("Відкрити")
        self.dup_reveal_btn = QPushButton("Показати у Провіднику")
        self.dup_delete_btn = QPushButton("Видалити вибраний файл")
        self.dup_delete_btn.setObjectName("accent")

        self.dup_open_btn.clicked.connect(self._open_selected_duplicate)
        self.dup_reveal_btn.clicked.connect(self._reveal_selected_duplicate)
        self.dup_delete_btn.clicked.connect(self._delete_selected_duplicate)

        actions.addWidget(self.dup_open_btn)
        actions.addWidget(self.dup_reveal_btn)
        actions.addWidget(self.dup_delete_btn)
        actions.addStretch(1)

        split = QSplitter()
        split.addWidget(self.duplicates_table)
        split.addWidget(self.duplicate_files_table)
        split.setStretchFactor(0, 2)
        split.setStretchFactor(1, 3)
        split.setSizes([500, 900])

        layout.addWidget(split)
        layout.addLayout(actions)
        return page

    def _build_categories_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)

        self.categories_list = QListWidget()
        self.category_name_input = QLineEdit()
        self.category_name_input.setPlaceholderText("Назва категорії")
        self.category_keywords_input = QLineEdit()
        self.category_keywords_input.setPlaceholderText("Ключові слова через кому")

        btns = QHBoxLayout()
        add_btn = QPushButton("Додати")
        edit_btn = QPushButton("Оновити")
        del_btn = QPushButton("Видалити")
        add_btn.clicked.connect(self._add_category)
        edit_btn.clicked.connect(self._edit_category)
        del_btn.clicked.connect(self._delete_category)

        btns.addWidget(add_btn)
        btns.addWidget(edit_btn)
        btns.addWidget(del_btn)

        layout.addWidget(self.categories_list)
        layout.addWidget(self.category_name_input)
        layout.addWidget(self.category_keywords_input)
        layout.addLayout(btns)
        return page

    def _create_menu(self) -> None:
        menu = self.menuBar()
        file_menu = menu.addMenu("Файл")

        refresh_action = QAction("Оновити", self)
        refresh_action.triggered.connect(self.refresh_all)
        file_menu.addAction(refresh_action)

        exit_action = QAction("Вихід", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def _load_settings(self) -> None:
        theme = self.repository.get_setting("theme", "dark")
        self.settings_page.set_theme(theme)

        fulltext = self.repository.get_setting("full_text_indexing", "1") == "1"
        self.settings_page.set_fulltext(fulltext)

        tesseract_path = self.repository.get_setting("tesseract_path", "")
        self.settings_page.set_tesseract_path(tesseract_path)
        self._set_tesseract_path(tesseract_path, save=False)
        self._check_tesseract()

        self._apply_theme(theme)

    def _apply_theme(self, theme: str) -> None:
        self.repository.set_setting("theme", theme)
        style_file = Path("resources/styles/light.qss" if theme == LIGHT_THEME else "resources/styles/dark.qss")
        try:
            with style_file.open("r", encoding="utf-8") as f:
                QApplication.instance().setStyleSheet(f.read())
        except Exception as exc:
            self.log.warning("Не вдалося завантажити тему: %s", exc)

    def _toggle_fulltext(self, enabled: bool) -> None:
        self.repository.set_setting("full_text_indexing", "1" if enabled else "0")

    def _set_tesseract_path(self, path: str, save: bool = True) -> None:
        value = (path or "").strip()
        if save:
            self.repository.set_setting("tesseract_path", value)

        if value:
            os.environ["FILEMIND_TESSERACT_CMD"] = value
        else:
            os.environ.pop("FILEMIND_TESSERACT_CMD", None)

    def _check_tesseract(self) -> None:
        configured = self.repository.get_setting("tesseract_path", "").strip()
        if configured:
            p = Path(configured)
            if p.exists() and p.name.lower() == "tesseract.exe":
                self.settings_page.set_tesseract_status("OCR: tesseract.exe знайдено", ok=True)
            else:
                self.settings_page.set_tesseract_status("OCR: шлях некоректний", ok=False)
            return

        found = shutil.which("tesseract")
        if found:
            self.settings_page.set_tesseract_status(f"OCR: знайдено в PATH ({found})", ok=True)
        else:
            self.settings_page.set_tesseract_status(
                "OCR: не знайдено. Вкажіть шлях до tesseract.exe у налаштуваннях.",
                ok=False,
            )

    def _select_scan_roots(self) -> None:
        choice, ok = QInputDialog.getItem(
            self,
            "Джерела сканування",
            "Оберіть джерело:",
            [
                "Усі локальні диски",
                "Окремий диск",
                "Окрема папка",
                "Робочий стіл",
                "Документи",
                "Завантаження",
            ],
            0,
            False,
        )
        if not ok:
            return

        roots: list[str] = []
        if choice == "Усі локальні диски":
            roots = [str(d) for d in FileScanner.get_local_drives()]
        elif choice == "Окремий диск":
            drives = [str(d) for d in FileScanner.get_local_drives()]
            drive, ok_drive = QInputDialog.getItem(self, "Окремий диск", "Диск:", drives, 0, False)
            if ok_drive and drive:
                roots = [drive]
        elif choice == "Окрема папка":
            folder = QFileDialog.getExistingDirectory(self, "Оберіть папку")
            if folder:
                roots = [folder]
        else:
            quick = FileScanner.quick_locations()
            if choice in quick:
                roots = [str(quick[choice])]

        if roots:
            self.repository.set_setting("last_scan_roots", json.dumps(roots, ensure_ascii=False))
            QMessageBox.information(self, "FileMind", "Джерела сканування оновлено.")

    def _get_scan_roots(self) -> list[Path]:
        raw = self.repository.get_setting("last_scan_roots", "[]")
        try:
            roots = json.loads(raw)
            if not isinstance(roots, list):
                roots = []
        except Exception:
            roots = []

        if not roots:
            roots = [str(p) for p in FileScanner.quick_locations().values()]

        return [Path(p) for p in roots]

    def _start_scan(self) -> None:
        if self.scan_worker and self.scan_worker.isRunning():
            QMessageBox.information(self, "FileMind", "Сканування вже виконується.")
            return

        roots = self._get_scan_roots()
        if not roots:
            QMessageBox.warning(self, "FileMind", "Немає доступних джерел сканування.")
            return

        self.scan_dialog = ScanDialog()
        self.scan_worker = ScanWorker(self.repository, roots, self)
        self.scan_button.setEnabled(False)

        self.scan_worker.progress.connect(self.scan_dialog.update_progress)
        self.scan_worker.status.connect(self.scan_dialog.update_status)
        self.scan_worker.finished_scan.connect(self._on_scan_finished)
        self.scan_worker.finished.connect(self._cleanup_scan_resources)

        self.scan_dialog.pause_clicked.connect(self.scan_worker.pause_scan)
        self.scan_dialog.resume_clicked.connect(self.scan_worker.resume_scan)
        self.scan_dialog.stop_clicked.connect(self.scan_worker.stop_scan)
        self.scan_dialog.rejected.connect(self._on_scan_dialog_closed)

        self.scan_worker.start()
        self.scan_dialog.exec()

    def _on_scan_finished(self, stats: dict) -> None:
        if self.scan_dialog:
            self.scan_dialog.finish_and_close(
                f"Готово: scanned={stats.get('scanned_files', 0)}, indexed={stats.get('indexed_files', 0)}, failed={stats.get('failed_files', 0)}"
            )
        self.refresh_all()

    def _on_scan_dialog_closed(self) -> None:
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.stop_scan()

    def _cleanup_scan_resources(self) -> None:
        self.scan_button.setEnabled(True)
        self.scan_worker = None
        self.scan_dialog = None

    def _on_page_changed(self, page: str) -> None:
        mapping = {
            "Головна": 0,
            "Усі документи": 1,
            "PDF": 1,
            "Word": 1,
            "Текстові документи": 1,
            "Обране": 1,
            "Нещодавні": 1,
            "Дублікати": 2,
            "Часова шкала": 3,
            "Категорії": 4,
            "AI-чат": 5,
            "Налаштування": 6,
        }
        self.pages.setCurrentIndex(mapping.get(page, 0))

        self.current_favorites = page == "Обране"
        self.current_duplicates = page == "Дублікати"

        if page == "PDF":
            self.current_extension = ".pdf"
        elif page == "Word":
            self.current_extension = "word"
        elif page == "Текстові документи":
            self.current_extension = ".txt"
        else:
            self.current_extension = None

        if page == "Нещодавні":
            self.current_sort, self.current_order = "modified_at", "DESC"

        self.current_offset = 0
        self.refresh_documents()
        self.refresh_duplicates()
        self.refresh_timeline()

    def _on_search(self, text: str) -> None:
        self.current_search = text.strip()
        self.current_offset = 0
        self.refresh_documents()

    def _on_filters_changed(self) -> None:
        ext = self.type_filter.currentData()
        if ext == "word":
            self.current_extension = "word"
        else:
            self.current_extension = ext

        cat = self.category_filter.currentData()
        self.current_category_id = cat

        sort_by, order = self.sort_filter.currentData()
        self.current_sort = sort_by
        self.current_order = order

        disk = self.disk_filter.currentData()
        folder = self.folder_filter.text().strip()
        self.current_path_prefix = folder or (f"{disk}\\" if disk else None)

        min_kb = self.min_size_spin.value()
        max_kb = self.max_size_spin.value()
        self.current_min_size = min_kb * 1024 if min_kb > 0 else None
        self.current_max_size = max_kb * 1024 if max_kb > 0 else None

        c_from = self.created_from_date.date()
        self.current_created_from = (
            f"{c_from.toString('yyyy-MM-dd')}T00:00:00"
            if c_from > self.created_from_date.minimumDate()
            else None
        )
        m_from = self.modified_from_date.date()
        self.current_modified_from = (
            f"{m_from.toString('yyyy-MM-dd')}T00:00:00"
            if m_from > self.modified_from_date.minimumDate()
            else None
        )

        self.current_offset = 0
        self.refresh_documents()

    def _on_view_changed(self) -> None:
        mode = self.view_mode.currentData()
        self.current_view_mode = mode
        self.docs_stack.setCurrentIndex(0 if mode == "table" else 1)

    def refresh_all(self) -> None:
        self._reload_categories()
        self._reload_disks()
        self.refresh_dashboard()
        self.refresh_documents()
        self.refresh_duplicates()
        self.refresh_timeline()

    def refresh_timeline(self) -> None:
        self.timeline_page.update_timeline(self.repository.timeline_distribution())

    def refresh_dashboard(self) -> None:
        self.dashboard_page.update_stats(self.repository.stats())
        self.dashboard_page.update_distribution(self.repository.category_distribution())

    def refresh_documents(self) -> None:
        smart_query = self.ai.smart_fts_query(self.current_search) if self.current_search else ""
        extension = self.current_extension
        if extension == "word":
            rows_doc = self.repository.query_documents(
                search=smart_query,
                extension=".doc",
                category_id=self.current_category_id,
                path_prefix=self.current_path_prefix,
                min_size=self.current_min_size,
                max_size=self.current_max_size,
                created_from=self.current_created_from,
                created_to=self.current_created_to,
                modified_from=self.current_modified_from,
                modified_to=self.current_modified_to,
                favorites_only=self.current_favorites,
                duplicates_only=False,
                limit=PAGE_SIZE,
                offset=self.current_offset,
                sort_by=self.current_sort,
                sort_order=self.current_order,
            )
            rows_docx = self.repository.query_documents(
                search=smart_query,
                extension=".docx",
                category_id=self.current_category_id,
                path_prefix=self.current_path_prefix,
                min_size=self.current_min_size,
                max_size=self.current_max_size,
                created_from=self.current_created_from,
                created_to=self.current_created_to,
                modified_from=self.current_modified_from,
                modified_to=self.current_modified_to,
                favorites_only=self.current_favorites,
                duplicates_only=False,
                limit=PAGE_SIZE,
                offset=self.current_offset,
                sort_by=self.current_sort,
                sort_order=self.current_order,
            )
            rows = rows_doc + rows_docx
            rows = rows[:PAGE_SIZE]
        else:
            rows = self.repository.query_documents(
                search=smart_query,
                extension=extension,
                category_id=self.current_category_id,
                path_prefix=self.current_path_prefix,
                min_size=self.current_min_size,
                max_size=self.current_max_size,
                created_from=self.current_created_from,
                created_to=self.current_created_to,
                modified_from=self.current_modified_from,
                modified_to=self.current_modified_to,
                favorites_only=self.current_favorites,
                duplicates_only=self.current_duplicates,
                limit=PAGE_SIZE,
                offset=self.current_offset,
                sort_by=self.current_sort,
                sort_order=self.current_order,
            )

        docs = [dict(r) for r in rows]
        self.table.set_documents(docs)

        if docs:
            self.preview.set_document(docs[0])
        else:
            self.preview.clear_preview()

        self._render_cards(docs)
        page_num = self.current_offset // PAGE_SIZE + 1
        self.page_info.setText(f"Сторінка {page_num}")
        self.prev_btn.setEnabled(self.current_offset > 0)
        self.next_btn.setEnabled(len(docs) >= PAGE_SIZE)

    def refresh_duplicates(self) -> None:
        finder = DuplicateFinder(self.repository)
        groups = finder.find_groups()
        self.duplicate_groups_data = groups

        self.duplicates_table.setRowCount(len(groups))
        for r, group in enumerate(groups):
            self.duplicates_table.setItem(r, 0, QTableWidgetItem(group["sha256"]))
            self.duplicates_table.setItem(r, 1, QTableWidgetItem(str(group["count"])))
            self.duplicates_table.setItem(r, 2, QTableWidgetItem(str(group["size"])))
            self.duplicates_table.setItem(r, 3, QTableWidgetItem(str(group["wasted_bytes"])))

        self.duplicate_files_data = []
        self.duplicate_files_table.setRowCount(0)
        if groups:
            self.duplicates_table.selectRow(0)

    def _on_duplicate_group_selected(self) -> None:
        row = self.duplicates_table.currentRow()
        if row < 0 or row >= len(self.duplicate_groups_data):
            self.duplicate_files_data = []
            self.duplicate_files_table.setRowCount(0)
            return

        files = self.duplicate_groups_data[row].get("files", [])
        self.duplicate_files_data = files
        self.duplicate_files_table.setRowCount(len(files))
        for r, f in enumerate(files):
            self.duplicate_files_table.setItem(r, 0, QTableWidgetItem(str(f.get("id", ""))))
            self.duplicate_files_table.setItem(r, 1, QTableWidgetItem(str(f.get("file_name", ""))))
            self.duplicate_files_table.setItem(r, 2, QTableWidgetItem(str(f.get("path", ""))))
            self.duplicate_files_table.setItem(r, 3, QTableWidgetItem(str(f.get("size", 0))))

        if files:
            self.duplicate_files_table.selectRow(0)

    def _selected_duplicate_file(self) -> dict | None:
        row = self.duplicate_files_table.currentRow()
        if row < 0 or row >= len(self.duplicate_files_data):
            return None
        return self.duplicate_files_data[row]

    def _open_selected_duplicate(self, *_args) -> None:
        file_data = self._selected_duplicate_file()
        if not file_data:
            return
        self._open_document(file_data)

    def _reveal_selected_duplicate(self) -> None:
        file_data = self._selected_duplicate_file()
        if not file_data:
            return
        self._reveal_document(file_data)

    def _delete_selected_duplicate(self) -> None:
        file_data = self._selected_duplicate_file()
        if not file_data:
            QMessageBox.information(self, "FileMind", "Оберіть файл дубліката для видалення.")
            return

        path = str(file_data.get("path", ""))
        if not path:
            QMessageBox.warning(self, "FileMind", "Шлях до файла відсутній.")
            return

        confirm = QMessageBox.question(
            self,
            "Підтвердження видалення",
            f"Видалити файл?\n\n{path}\n\nДія незворотна.",
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        except Exception as exc:
            QMessageBox.warning(self, "Помилка", f"Не вдалося видалити файл: {exc}")
            return

        doc_id = file_data.get("id")
        if doc_id is not None:
            self.repository.conn.execute("DELETE FROM documents WHERE id = ?", (int(doc_id),))
            self.repository.conn.commit()

        QMessageBox.information(self, "FileMind", "Файл видалено.")
        self.refresh_all()

    def _render_cards(self, docs: list[dict]) -> None:
        while self.cards_layout.count() > 0:
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        for doc in docs:
            card = DocumentCard(doc)
            self._bind_doc_actions(card)
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch(1)

    def _reload_categories(self) -> None:
        rows = self.repository.get_categories()

        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("Усі категорії", None)
        for r in rows:
            self.category_filter.addItem(r["name"], r["id"])
        self.category_filter.blockSignals(False)

        self.categories_list.clear()
        for r in rows:
            self.categories_list.addItem(f"{r['id']}: {r['name']} [{r['keywords']}]")

    def _reload_disks(self) -> None:
        disks = self.repository.available_disks()
        self.disk_filter.blockSignals(True)
        selected = self.disk_filter.currentData()
        self.disk_filter.clear()
        self.disk_filter.addItem("Усі диски", None)
        for disk in disks:
            self.disk_filter.addItem(disk, disk)
        idx = self.disk_filter.findData(selected)
        if idx >= 0:
            self.disk_filter.setCurrentIndex(idx)
        self.disk_filter.blockSignals(False)

    def _add_category(self) -> None:
        name = self.category_name_input.text().strip()
        kws = self.category_keywords_input.text().strip()
        if not name:
            return
        self.repository.upsert_category(name, kws)
        self._reload_categories()

    def _edit_category(self) -> None:
        item = self.categories_list.currentItem()
        if not item:
            return
        try:
            cid = int(item.text().split(":", 1)[0])
        except Exception:
            return
        name = self.category_name_input.text().strip()
        kws = self.category_keywords_input.text().strip()
        if not name:
            return
        self.repository.upsert_category(name, kws, category_id=cid)
        self._reload_categories()

    def _delete_category(self) -> None:
        item = self.categories_list.currentItem()
        if not item:
            return
        try:
            cid = int(item.text().split(":", 1)[0])
        except Exception:
            return
        self.repository.delete_category(cid)
        self._reload_categories()

    def _prev_page(self) -> None:
        if self.current_offset >= PAGE_SIZE:
            self.current_offset -= PAGE_SIZE
            self.refresh_documents()

    def _next_page(self) -> None:
        self.current_offset += PAGE_SIZE
        self.refresh_documents()

    def _clear_index(self) -> None:
        if QMessageBox.question(self, "Підтвердження", "Очистити локальний індекс?") == QMessageBox.Yes:
            self.repository.clear_index()
            self.refresh_all()

    def _bind_doc_actions(self, widget) -> None:
        widget.open_requested.connect(self._open_document)
        widget.preview_requested.connect(self._preview_document)
        widget.reveal_requested.connect(self._reveal_document)
        widget.copy_requested.connect(self._copy_path)
        widget.favorite_requested.connect(self._toggle_favorite)
        widget.info_requested.connect(self._show_info)
        widget.category_requested.connect(self._change_category)
        widget.tags_requested.connect(self._edit_tags)

    def _preview_document(self, doc: dict) -> None:
        self.preview.set_document(doc)

    def _open_document(self, doc: dict) -> None:
        try:
            os.startfile(doc["path"])
        except Exception as exc:
            QMessageBox.warning(self, "Помилка", f"Не вдалося відкрити файл: {exc}")

    def _reveal_document(self, doc: dict) -> None:
        try:
            subprocess.Popen(["explorer.exe", "/select,", doc["path"]], shell=False)
        except Exception as exc:
            QMessageBox.warning(self, "Помилка", f"Не вдалося відкрити Провідник: {exc}")

    def _copy_path(self, doc: dict) -> None:
        QApplication.clipboard().setText(doc["path"])

    def _toggle_favorite(self, doc: dict) -> None:
        doc_id = int(doc["id"])
        enabled = not bool(doc.get("is_favorite", 0))
        self.repository.set_favorite(doc_id, enabled)
        self.refresh_documents()

    def _export_to_excel(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Зберегти каталог",
            "filemind_catalog.xlsx",
            "Excel (*.xlsx)",
        )
        if not path:
            return

        try:
            rows = self.repository.export_rows()
            wb = Workbook()
            ws = wb.active
            ws.title = "FileMind"
            headers = [
                "ID",
                "Назва",
                "Шлях",
                "Тип",
                "Розмір",
                "Створено",
                "Змінено",
                "Сторінок",
                "Слів",
                "Опис",
                "Категорія",
                "Теги",
                "SHA-256",
                "Статус",
                "Останнє сканування",
            ]
            ws.append(headers)
            for r in rows:
                ws.append(
                    [
                        r["id"],
                        r["file_name"],
                        r["path"],
                        r["extension"],
                        r["size"],
                        r["created_at"],
                        r["modified_at"],
                        r["pages"],
                        r["words"],
                        r["description"],
                        r["category"],
                        r["tags_text"],
                        r["sha256"],
                        r["status"],
                        r["last_scanned_at"],
                    ]
                )

            wb.save(path)
            QMessageBox.information(self, "FileMind", f"Експорт завершено:\n{path}")
        except Exception as exc:
            QMessageBox.warning(self, "Помилка", f"Не вдалося експортувати: {exc}")

    def _ask_ai_chat(self, question: str) -> None:
        answer = self.ai.answer_question(question)
        self.chat_page.set_answer(answer)

    def _show_info(self, doc: dict) -> None:
        similar_txt = ""
        try:
            doc_id = int(doc.get("id", 0))
            if doc_id:
                similar = self.ai.find_similar_documents(doc_id, limit=3)
                if similar:
                    lines = ["\n\nСхожі документи:"]
                    for s in similar:
                        lines.append(f"- {s.get('file_name')} | схожість: {s.get('similarity')}")
                    similar_txt = "\n".join(lines)
        except Exception:
            similar_txt = ""

        txt = (
            f"Назва: {doc.get('file_name')}\n"
            f"Шлях: {doc.get('path')}\n"
            f"Тип: {doc.get('extension')}\n"
            f"Розмір: {doc.get('size')}\n"
            f"Створено: {doc.get('created_at')}\n"
            f"Змінено: {doc.get('modified_at')}\n"
            f"Сторінок: {doc.get('pages')}\n"
            f"Слів: {doc.get('words')}\n"
            f"SHA-256: {doc.get('sha256')}\n"
            f"Статус: {doc.get('status')}"
            f"{similar_txt}"
        )
        QMessageBox.information(self, "Інформація про документ", txt)

    def _change_category(self, doc: dict) -> None:
        categories = self.repository.get_categories()
        names = [c["name"] for c in categories]
        name, ok = QInputDialog.getItem(self, "Категорія", "Оберіть категорію:", names, 0, False)
        if not ok:
            return
        cat_id = None
        for c in categories:
            if c["name"] == name:
                cat_id = c["id"]
                break
        self.repository.update_document_category(int(doc["id"]), cat_id)
        self.refresh_documents()

    def _edit_tags(self, doc: dict) -> None:
        current = doc.get("tags_text", "") or ""
        text, ok = QInputDialog.getText(
            self,
            "Теги",
            "Вкажіть теги через кому:",
            text=current,
        )
        if not ok:
            return
        tags = [t.strip() for t in text.split(",") if t.strip()]
        self.repository.update_document_tags(int(doc["id"]), tags)
        self.refresh_documents()
