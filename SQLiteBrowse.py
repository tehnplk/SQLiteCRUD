import sqlite3
import os
import sys
from PyQt6.QtCore import Qt, QPoint, QSettings
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem,
    QWidget, QVBoxLayout, QDialog, QDialogButtonBox, QLineEdit, QFormLayout, QHBoxLayout, QPushButton, QInputDialog, QComboBox
)
from SQLiteBrowse_ui import SQLiteBrowseUI


class SQLiteBrowse(SQLiteBrowseUI):
    def __init__(self) -> None:
        super().__init__()
        self.actionOpenDb.triggered.connect(self.open_db)
        self._conn = None
        self._db_path = None
        self._current_table_name = None
        self._last_dir = self._load_last_dir()
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.tabs.customContextMenuRequested.connect(self._on_tab_context_menu)

    def open_db(self) -> None:
        start_dir = self._last_dir if self._last_dir else ""
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open SQLite Database",
            start_dir,
            "SQLite DB Files (*.db *.sqlite *.sqlite3 *.db3);;All Files (*.*)"
        )
        if not path:
            return
        # Remember the full path of the selected file
        self._last_dir = os.path.dirname(path)
        self._save_last_dir(path)
        self.set_path_display(path)
        self._open_connection(path)
        self._list_tables()

    def _current_table_widget(self) -> QTableWidget | None:
        current = self.tabs.currentWidget()
        if not current:
            return None
        layout = current.layout()
        if not layout:
            return None
        item = layout.itemAt(0)
        if not item:
            return None
        widget = item.widget()
        return widget if isinstance(widget, QTableWidget) else None

    def _on_tab_changed(self, index: int) -> None:
        if index >= 0:
            self._current_table_name = self.tabs.tabText(index)
        else:
            self._current_table_name = None

    def _load_last_dir(self) -> str | None:
        settings = QSettings("MyCompany", "SQLiteBrowse")
        last_file = settings.value("last_file", type=str)
        if last_file and os.path.isfile(last_file):
            return os.path.dirname(last_file)
        return None

    def _save_last_dir(self, dir_path: str) -> None:
        settings = QSettings("MyCompany", "SQLiteBrowse")
        settings.setValue("last_file", dir_path)

    def _on_tab_context_menu(self, pos: QPoint) -> None:
        table_name = self.show_tab_context_menu(pos)
        if not table_name or not self._conn:
            return
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"ต้องการลบตาราง '{table_name}' ใช่หรือไม่?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            cur = self._conn.cursor()
            cur.execute(f'DROP TABLE IF EXISTS "{table_name}"')
            self._conn.commit()
            # Refresh table list
            self._list_tables()
        except Exception as e:
            print(f"[EXCEPTION] _on_tab_context_menu: {e}")
            QMessageBox.critical(self, "Error", str(e))

    def _open_connection(self, path: str) -> None:
        if self._conn:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None
        try:
            self._conn = sqlite3.connect(path)
            # แสดงคำสั่ง SQL ทุกคำสั่งที่ execute ลง console เพื่อช่วย debug
            if hasattr(self._conn, "set_trace_callback"):
                self._conn.set_trace_callback(lambda sql: print(f"[SQL] {sql}"))
            self._db_path = path
            self.setWindowTitle(f"SQLite Browser - {path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _list_tables(self) -> None:
        if not self._conn:
            return
        try:
            cur = self._conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;")
            tables = [r[0] for r in cur.fetchall()]
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
            return
        self.tabs.clear()
        for t in tables:
            self._add_table_tab(t)

    def _add_table_tab(self, table_name: str) -> None:
        btn_add, btn_update, btn_delete, btn_add_column, btn_remove_column, table = self.create_tab_with_buttons(table_name)

        # Connect per-tab buttons to CRUD actions for this table
        btn_add.clicked.connect(lambda checked=False, tn=table_name: self._add_row_for_table(tn))
        btn_update.clicked.connect(lambda checked=False, tn=table_name, tw=table: self._update_row_for_table(tn, tw))
        btn_delete.clicked.connect(lambda checked=False, tn=table_name, tw=table: self._delete_row_for_table(tn, tw))
        btn_add_column.clicked.connect(lambda checked=False, tn=table_name: self._add_column_for_table(tn))
        btn_remove_column.clicked.connect(lambda checked=False, tn=table_name: self._remove_column_for_table(tn))
        table.doubleClicked.connect(lambda index, tn=table_name, tw=table: self._update_row_for_table(tn, tw))

        self._load_table_preview(table_name, table)

    def _load_table_preview(self, table_name: str, view: QTableWidget, limit: int = 100) -> None:
        if not self._conn:
            return
        try:
            cur = self._conn.cursor()
            cur.execute(f"SELECT * FROM '{table_name}' LIMIT {limit}")
            rows = cur.fetchall()
            headers = [d[0] for d in cur.description] if cur.description else []
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
            return
        view.clear()
        view.setColumnCount(len(headers))
        view.setHorizontalHeaderLabels(headers)
        view.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                # แสดงค่า NULL จากฐานข้อมูลเป็นช่องว่าง ไม่ใช่คำว่า "None"
                display_text = "" if val is None else str(val)
                item = QTableWidgetItem(display_text)
                if isinstance(val, (int, float)):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                view.setItem(r, c, item)
        view.resizeColumnsToContents()

    def _add_row_for_table(self, table_name: str) -> None:
        if not self._conn:
            QMessageBox.warning(self, "คำเตือน", "ยังไม่ได้เปิดฐานข้อมูล")
            return
        dlg = _RowEditDialog(self, self._conn, table_name, mode="add")
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._refresh_table(table_name)

    def _add_column_for_table(self, table_name: str) -> None:
        if not self._conn:
            QMessageBox.warning(self, "คำเตือน", "ยังไม่ได้เปิดฐานข้อมูล")
            return
        dlg = _AddColumnDialog(self, table_name)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        col_name = dlg.name_edit.text().strip()
        if not col_name:
            return
        col_type = dlg.type_combo.currentText()
        size_text = dlg.size_edit.text().strip()

        type_def = col_type
        if size_text:
            try:
                size_val = int(size_text)
                if size_val > 0:
                    type_def = f"{col_type}({size_val})"
            except ValueError:
                pass

        # ป้องกันไม่ให้มี double quote ในชื่อคอลัมน์ เพื่อความปลอดภัยของ SQL
        safe_col_name = col_name.replace('"', "")
        sql = f'ALTER TABLE "{table_name}" ADD COLUMN "{safe_col_name}" {type_def}'
        try:
            cur = self._conn.cursor()
            # Log SQL to console explicitly for add-column operation
            print(f"[SQL-ADD-COLUMN] {sql}")
            cur.execute(sql)
            self._conn.commit()
            self._refresh_table(table_name)
        except Exception as e:
            # Log error and SQL to console for easier debugging
            print(f"[EXCEPTION] Add column failed: {e} | SQL: {sql}")
            QMessageBox.critical(self, "Error", str(e))

    def _remove_column_for_table(self, table_name: str) -> None:
        if not self._conn:
            QMessageBox.warning(self, "คำเตือน", "ยังไม่ได้เปิดฐานข้อมูล")
            return

        cur = self._conn.cursor()
        cur.execute(f'PRAGMA table_info("{table_name}")')
        cols_info = cur.fetchall()
        col_names = [info[1] for info in cols_info]
        if not col_names:
            QMessageBox.warning(self, "คำเตือน", "ไม่พบคอลัมน์ในตารางนี้")
            return

        col_name, ok = QInputDialog.getItem(
            self,
            "Remove Column",
            "เลือกคอลัมน์ที่ต้องการลบ:",
            col_names,
            0,
            False,
        )
        if not ok or not col_name:
            return

        safe_col_name = col_name.replace('"', "")
        sql = f'ALTER TABLE "{table_name}" DROP COLUMN "{safe_col_name}"'
        try:
            # Log SQL to console explicitly for remove-column operation
            print(f"[SQL-REMOVE-COLUMN] {sql}")
            cur.execute(sql)
            self._conn.commit()
            self._refresh_table(table_name)
        except Exception as e:
            # Log error and SQL to console for easier debugging
            print(f"[EXCEPTION] Remove column failed: {e} | SQL: {sql}")
            QMessageBox.critical(self, "Error", str(e))

    def _update_row_for_table(self, table_name: str, table_widget: QTableWidget) -> None:
        if not self._conn:
            QMessageBox.warning(self, "คำเตือน", "ยังไม่ได้เปิดฐานข้อมูล")
            return
        row = table_widget.currentRow()
        if row < 0:
            QMessageBox.warning(self, "คำเตือน", "กรุณาเลือกแถวที่ต้องการแก้ไข")
            return
        dlg = _RowEditDialog(self, self._conn, table_name, mode="update", row_index=row, table_widget=table_widget)
        result = dlg.exec()
        if result == QDialog.DialogCode.Accepted:
            self._refresh_table(table_name)
        elif result == QDialog.DialogCode.Rejected:
            # User cancelled, no warning needed
            pass
        else:
            # Dialog failed to accept due to validation/database error
            error_msg = getattr(dlg, '_error_message', 'การแก้ไขข้อมูลไม่สำเร็จ')
            QMessageBox.warning(self, "คำเตือน", error_msg)

    def _delete_row_for_table(self, table_name: str, table_widget: QTableWidget) -> None:
        if not self._conn:
            QMessageBox.warning(self, "คำเตือน", "ยังไม่ได้เปิดฐานข้อมูล")
            return
        row = table_widget.currentRow()
        if row < 0:
            QMessageBox.warning(self, "คำเตือน", "กรุณาเลือกแถวที่ต้องการลบ")
            return
        reply = QMessageBox.question(self, "Confirm Delete", "Delete selected row?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        cur = self._conn.cursor()
        cur.execute(f"PRAGMA table_info('{table_name}')")
        cols_info = cur.fetchall()
        pk_cols = [info[1] for info in cols_info if info[5]]
        if not pk_cols:
            pk_cols = [info[1] for info in cols_info]
        where_parts = []
        values = []
        for col in pk_cols:
            col_idx = cols_info.index(next(info for info in cols_info if info[1] == col))
            val_item = table_widget.item(row, col_idx)
            val = val_item.text() if val_item else ""
            where_parts.append(f'"{col}" = ?')
            values.append(val)
        sql = f'DELETE FROM "{table_name}" WHERE {" AND ".join(where_parts)}'
        try:
            cur.execute(sql, values)
            self._conn.commit()
            self._refresh_table(table_name)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _refresh_table(self, table_name: str) -> None:
        for i in range(self.tabs.count()):
            if self.tabs.tabText(i) == table_name:
                widget = self.tabs.widget(i)
                layout = widget.layout()
                # Find QTableWidget in layout (skip button layout)
                table = None
                for j in range(layout.count()):
                    item = layout.itemAt(j)
                    if item and isinstance(item.widget(), QTableWidget):
                        table = item.widget()
                        break
                if table:
                    self._load_table_preview(table_name, table)
                break


class _AddColumnDialog(QDialog):
    def __init__(self, parent, table_name: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Add Column - {table_name}")
        layout = QFormLayout(self)

        self.name_edit = QLineEdit()
        layout.addRow("Column name", self.name_edit)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["TEXT", "INTEGER", "REAL", "BLOB", "NUMERIC"])
        layout.addRow("Data type", self.type_combo)

        self.size_edit = QLineEdit()
        self.size_edit.setPlaceholderText("Size (optional, e.g. 50)")
        layout.addRow("Size", self.size_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


class _RowEditDialog(QDialog):
    def __init__(self, parent, conn: sqlite3.Connection, table_name: str, *, mode: str, row_index: int = -1, table_widget: QTableWidget | None = None) -> None:
        super().__init__(parent)
        self._conn = conn
        self._table_name = table_name
        self._mode = mode
        self._error_message = None
        self.setWindowTitle(f"{mode.title()} Row")
        self.resize(500, 300)
        layout = QFormLayout(self)
        self._editors = {}
        self._original_values = {}
        cur = self._conn.cursor()
        cur.execute(f"PRAGMA table_info('{self._table_name}')")
        cols_info = cur.fetchall()
        self._cols_info = cols_info
        for info in cols_info:
            col = info[1]
            le = QLineEdit()
            le.setMinimumHeight(32)
            # Focus in/out for background color
            def on_focus_in(event, widget=le):
                widget.setStyleSheet("background-color: #e0ffe0;")
                QLineEdit.focusInEvent(widget, event)
            def on_focus_out(event, widget=le):
                widget.setStyleSheet("")
                QLineEdit.focusOutEvent(widget, event)
            le.focusInEvent = on_focus_in
            le.focusOutEvent = on_focus_out
            if mode == "update" and row_index >= 0 and table_widget:
                val_item = table_widget.item(row_index, cols_info.index(info))
                val = val_item.text() if val_item else ""
                # Handle NULL values properly
                # หมายเหตุ: ช่องว่าง "" ให้ถือเป็น string ว่าง ไม่ใช่ NULL
                if val.lower() == "null":
                    val = None
                elif val == "None":
                    # Check if it's actually NULL in the database for this specific row
                    pk_cols = [info[1] for info in cols_info if info[5]]
                    if not pk_cols:
                        pk_cols = [info[1] for info in cols_info]
                    # Build WHERE for the specific row
                    where_parts = []
                    where_vals = []
                    for pk_col in pk_cols:
                        if pk_col == col:
                            continue  # Skip the column we're checking
                        pk_val_item = table_widget.item(row_index, cols_info.index(next(info for info in cols_info if info[1] == pk_col)))
                        pk_val = pk_val_item.text() if pk_val_item else ""
                        where_parts.append(f'"{pk_col}" = ?')
                        where_vals.append(pk_val)
                    if where_parts:
                        cur.execute(f'SELECT "{col}" FROM "{self._table_name}" WHERE {" AND ".join(where_parts)}', where_vals)
                        actual_val = cur.fetchone()
                        if actual_val and actual_val[0] is None:
                            val = None
                le.setText(val if val is not None else "")
                self._original_values[col] = val
            self._editors[col] = le
            label_font = QFont()
            label_font.setPointSize(label_font.pointSize() + 2)
            layout.addRow(col, le)
            # Set label font
            form_label = layout.labelForField(le)
            if form_label:
                form_label.setFont(label_font)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        # Add emoji icons to dialog buttons for clearer actions
        ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        cancel_button = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        if ok_button is not None:
            ok_button.setText("✅ ตกลง")
        if cancel_button is not None:
            cancel_button.setText("❌ ยกเลิก")

        layout.addRow(buttons)

    def accept(self) -> None:
        cur = self._conn.cursor()
        cols = [info[1] for info in self._cols_info]
        values = [self._editors[col].text() for col in cols]
        if self._mode == "add":
            placeholders = ", ".join(["?"] * len(cols))
            sql = f'INSERT INTO "{self._table_name}" VALUES ({placeholders})'
            try:
                cur.execute(sql, values)
                self._conn.commit()
                super().accept()
            except Exception as e:
                print(f"[EXCEPTION] Row add failed: {e}")
                self._error_message = f"การเพิ่มข้อมูลล้มเหลว: {str(e)}"
                QMessageBox.critical(self, "Error", self._error_message)
        elif self._mode == "update":
            # Build WHERE clause using primary keys from original values
            pk_cols = [info[1] for info in self._cols_info if info[5]]
            if not pk_cols:
                pk_cols = cols

            # แปลงค่าที่ผู้ใช้กรอกให้เป็นค่าที่จะส่งเข้า SQLite
            # ถ้าค่าเดิมเป็น NULL (จริง ๆ) และผู้ใช้ยังไม่กรอกอะไรเลย ให้เก็บเป็น NULL ต่อไป
            set_parts = []
            set_params = []
            for i, col in enumerate(cols):
                text_val = values[i]
                original_val = self._original_values.get(col, "")
                # NOTE: string "None" ถือว่าเป็นข้อความปกติ ไม่ใช่ NULL
                if (original_val is None) and text_val == "":
                    db_val = None
                else:
                    db_val = text_val
                set_parts.append(f'"{col}" = ?')
                set_params.append(db_val)
            set_clause = ", ".join(set_parts)

            # Build WHERE clause with original values (ใช้ค่าเดิมเท่านั้น)
            where_parts = []
            where_params = []
            for col in pk_cols:
                original_val = self._original_values.get(col, "")
                # ถ้าเดิมเป็น NULL หรือค่าว่าง ให้ where รองรับทั้ง '' และ NULL
                # เช่น ("check_new_pt" = '' OR "check_new_pt" IS NULL)
                if original_val is None or original_val == "":
                    where_parts.append(f'("{col}" = ? OR "{col}" IS NULL)')
                    # ใช้ string ว่างเป็นพารามิเตอร์เพื่อ match กรณีเก็บเป็น ''
                    where_params.append("" if original_val == "" else None)
                else:
                    # กรณีค่าปกติ ใช้เท่ากับตรง ๆ ด้วย parameter
                    where_parts.append(f'"{col}" = ?')
                    where_params.append(original_val)
            where_clause = " AND ".join(where_parts)

            sql = f'UPDATE "{self._table_name}" SET {set_clause} WHERE {where_clause}'
            all_params = set_params + where_params
            try:
                cur.execute(sql, all_params)
                rows_affected = cur.rowcount
                self._conn.commit()
                if rows_affected == 0:
                    raise Exception("ไม่พบแถวที่ตรงกับเงื่อนไข อาจมีการเปลี่ยนแปลงข้อมูลจากผู้ใช้อื่น")
                super().accept()
            except Exception as e:
                print(f"[EXCEPTION] Row update failed: {e}")
                self._error_message = f"การแก้ไขข้อมูลล้มเหลว: {str(e)}"
                QMessageBox.critical(self, "Error", self._error_message)
        else:
            return


def main() -> None:
    app = QApplication(sys.argv)
    # อ้างอิงไฟล์ PNG ตามตัวอย่าง: ใช้โฟลเดอร์ของสคริปต์เป็นฐาน
    script_dir = os.path.dirname(os.path.abspath(__file__))
    icon_path = os.path.join(script_dir, "database.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    w = SQLiteBrowse()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
