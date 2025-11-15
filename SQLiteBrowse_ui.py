from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QMenu, QToolBar, QLineEdit, QLabel


class SQLiteBrowseUI(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SQLite Browser")
        self.resize(1000, 700)
        # App icon
        self.setWindowIcon(QIcon("database.png"))

        # Global modern look & feel
        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #f3f4f6;
            }
            QLabel {
                font-size: 13px;
                color: #111827;
            }
            QLineEdit {
                padding: 6px 8px;
                border-radius: 6px;
                border: 1px solid #d1d5db;
                background-color: #ffffff;
            }
            QLineEdit:disabled {
                color: #6b7280;
                background-color: #f9fafb;
            }
            QPushButton {
                border-radius: 6px;
                padding: 6px 14px;
                border: 1px solid #d1d5db;
                background-color: #ffffff;
                color: #111827;
            }
            QPushButton:hover {
                background-color: #e5e7eb;
            }
            QPushButton:pressed {
                background-color: #d1d5db;
            }
            QTabBar::tab {
                padding: 8px 16px;
                margin-right: 4px;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                background-color: #e5e7eb;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                font-weight: 600;
            }
            QTabWidget::pane {
                border-top: 1px solid #e5e7eb;
                background-color: transparent;
            }
            """
        )

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(False)
        self.tabs.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tabs.setContentsMargins(16, 12, 16, 16)

        # Top panel: label, path display, browse button
        top_panel = QWidget()
        top_layout = QHBoxLayout(top_panel)
        top_layout.setContentsMargins(12, 12, 12, 12)
        lbl = QLabel("เลือกไฟล์:")
        self.path_edit = QLineEdit()
        self.path_edit.setReadOnly(True)
        self.path_edit.setPlaceholderText("ยังไม่ได้เลือกไฟล์")
        self.btn_browse = QPushButton("...")
        self.btn_browse.setFixedWidth(44)
        top_layout.addWidget(lbl)
        top_layout.addWidget(self.path_edit, 1)
        top_layout.addWidget(self.btn_browse)

        # Main layout
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(12, 8, 12, 12)
        main_layout.setSpacing(12)
        main_layout.addWidget(top_panel)
        main_layout.addWidget(self.tabs)
        self.setCentralWidget(main_widget)

        # Action for opening database (used by logic)
        self.actionOpenDb = QAction("เลือกไฟล์", self)
        self.actionOpenDb.setShortcut("Ctrl+O")
        self.btn_browse.clicked.connect(self.actionOpenDb.trigger)

    def set_path_display(self, path: str) -> None:
        self.path_edit.setText(path)

    def create_tab_with_buttons(self, table_name: str) -> tuple[QPushButton, QPushButton, QPushButton, QPushButton, QPushButton, QTableWidget]:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Button row: Add (+), Update (/), Delete (x)
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("➕ เพิ่มแถว")
        btn_update = QPushButton("✅ ปรับปรุง")
        btn_delete = QPushButton("❌ ลบ")
        btn_add_column = QPushButton("➕ Add Column")
        btn_remove_column = QPushButton("🗑️ Remove Column")
        btn_add.setFixedSize(110, 32)
        btn_update.setFixedSize(120, 32)
        btn_delete.setFixedSize(100, 32)
        btn_add_column.setFixedSize(130, 32)
        btn_remove_column.setFixedSize(150, 32)
        btn_add.setToolTip("เพิ่มแถวใหม่")
        btn_update.setToolTip("ปรับปรุงแถวที่เลือก")
        btn_delete.setToolTip("ลบแถวที่เลือก")
        btn_add_column.setToolTip("เพิ่มคอลัมน์ใหม่")
        btn_remove_column.setToolTip("ลบคอลัมน์ออกจากตาราง")
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_update)
        btn_layout.addWidget(btn_delete)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_add_column)
        btn_layout.addWidget(btn_remove_column)
        layout.addLayout(btn_layout)

        # Instruction label below buttons
        hint_label = QLabel("ดับเบิลคลิกเพื่อแก้ไข")
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_label.setStyleSheet("color: gray; font-size: 13px; font-weight: bold;")
        layout.addWidget(hint_label)

        table = QTableWidget()
        layout.addWidget(table)
        self.tabs.addTab(widget, table_name)
        return btn_add, btn_update, btn_delete, btn_add_column, btn_remove_column, table

    def show_tab_context_menu(self, pos: QPoint) -> str | None:
        tab_index = self.tabs.tabBar().tabAt(pos)
        if tab_index == -1:
            return None
        menu = QMenu(self)
        action_delete = QAction("ลบตารางนี้", self)
        menu.addAction(action_delete)
        result = menu.exec(self.tabs.tabBar().mapToGlobal(pos))
        if result is action_delete:
            return self.tabs.tabText(tab_index)
        return None
