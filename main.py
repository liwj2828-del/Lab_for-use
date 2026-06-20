# -*- coding: utf-8 -*-
import sys
import os
import json
import uuid
import traceback
import winsound
from datetime import datetime, date
from PyQt5.QtCore import Qt, QPoint, QSize, QRect, QTimer, pyqtSignal, QDate
from PyQt5.QtMultimedia import QSound
from PyQt5.QtGui import (
    QPainter, QColor, QBrush, QPen, QFont, QCursor, QIcon,
    QRadialGradient, QPainterPath, QPixmap, QFontMetrics
)
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QHBoxLayout, QVBoxLayout, QPushButton,
    QLineEdit, QListWidget, QListWidgetItem, QCheckBox, QFrame, QMenu,
    QAction, QSystemTrayIcon, QStyle, QSizePolicy, QMessageBox, QDateEdit,
    QCalendarWidget
)


def get_data_path():
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "todo_data.json")


def get_sound_path():
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "done.wav")


def load_todos():
    try:
        path = get_data_path()
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return []


def save_todos(todos):
    try:
        with open(get_data_path(), "w", encoding="utf-8") as f:
            json.dump(todos, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def play_ding_sound():
    try:
        # 使用自定义WAV钢琴音，G5->C6双音，清脆完成激励音
        sound_path = get_sound_path()
        if os.path.exists(sound_path):
            sound = QSound(sound_path)
            sound.play()
        else:
            # 兜底：Windows系统提示音
            winsound.PlaySound(
                "SystemAsterisk",
                winsound.SND_ALIAS | winsound.SND_ASYNC | winsound.SND_NODEFAULT
            )
    except Exception:
        try:
            winsound.MessageBeep(winsound.MB_OK)
        except Exception:
            pass


class TodoItemWidget(QWidget):
    removed = pyqtSignal(str)
    toggled = pyqtSignal(str, bool)

    def __init__(self, todo_id, text, done, ddl=None, parent=None):
        super().__init__(parent)
        self.todo_id = todo_id
        self.done = done
        self.ddl = ddl
        self.text_content = text
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self.card = QFrame(self)
        self.card.setGeometry(4, 4, 372, 0)
        self.card.setStyleSheet(
            "QFrame{background:#FFFFFF;border:1px solid #EBEEF5;"
            "border-radius:16px;}"
        )

        self.check_btn = QPushButton("", self.card)
        self.check_btn.setFixedSize(28, 28)
        self.check_btn.move(16, 14)
        self.check_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self._update_check_btn_style()
        self.check_btn.clicked.connect(self._on_toggle)

        self.label = QLabel(text, self.card)
        self.label.setGeometry(54, 12, 268, 22)
        self.label.setFont(QFont("Microsoft YaHei", 10))
        self.label.setStyleSheet("color:#1A1A1A;")
        self.label.setWordWrap(True)
        self.label.setAlignment(Qt.AlignLeft | Qt.AlignTop)

        self.ddl_label = QLabel("", self.card)
        self.ddl_label.setGeometry(54, 38, 240, 28)
        self.ddl_label.setFont(QFont("Microsoft YaHei", 8))
        self.ddl_label.setStyleSheet("color:#8E8E93;")
        self.ddl_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        self.del_btn = QPushButton("", self.card)
        self.del_btn.setFixedSize(28, 28)
        self.del_btn.move(326, 14)
        self.del_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.del_btn.setStyleSheet(
            "QPushButton{background:transparent;color:#C7C7CC;border:none;"
            "border-radius:14px;font-size:16px;}"
            "QPushButton:hover{background:#FFE8E8;color:#F56C6C;}"
            "QPushButton:pressed{background:#FFD9D9;}"
        )
        self.del_btn.setText("×")
        self.del_btn.clicked.connect(self._on_remove)

        self._update_display()
        self._resize_for_text()

    def _update_check_btn_style(self):
        if self.done:
            self.check_btn.setStyleSheet(
                "QPushButton{background:#4A90E2;color:white;border:none;"
                "border-radius:14px;font-size:14px;font-weight:bold;}"
            )
            self.check_btn.setText("✓")
        else:
            self.check_btn.setStyleSheet(
                "QPushButton{background:#FFFFFF;border:2px solid #C7C7CC;"
                "border-radius:14px;color:#C7C7CC;font-size:12px;}"
                "QPushButton:hover{border:2px solid #4A90E2;color:#4A90E2;}"
            )
            self.check_btn.setText("")

    def _update_display(self):
        if self.done:
            self.label.setStyleSheet("color:#C7C7CC;text-decoration:line-through;")
        else:
            self.label.setStyleSheet("color:#1A1A1A;")
        self._update_check_btn_style()
        self._update_ddl_display()
        self._resize_for_text()

    def _update_ddl_display(self):
        if not self.ddl:
            self.ddl_label.setText("")
            self.ddl_label.setStyleSheet("color:#8E8E93;")
            return
        try:
            ddl_date = datetime.strptime(self.ddl, "%Y-%m-%d").date()
            today = date.today()
            diff = (ddl_date - today).days
            ddl_text = ddl_date.strftime("%m/%d")
            if self.done:
                self.ddl_label.setText("截止 " + ddl_text)
                self.ddl_label.setStyleSheet("color:#C7C7CC;")
            elif diff < 0:
                self.ddl_label.setText("已过期 " + ddl_text)
                self.ddl_label.setStyleSheet("color:#F56C6C;")
            elif diff == 0:
                self.ddl_label.setText("今天截止 " + ddl_text)
                self.ddl_label.setStyleSheet("color:#FF9500;")
            elif diff <= 3:
                self.ddl_label.setText(str(diff) + "天后 " + ddl_text)
                self.ddl_label.setStyleSheet("color:#FF9500;")
            else:
                self.ddl_label.setText("截止 " + ddl_text)
                self.ddl_label.setStyleSheet("color:#8E8E93;")
        except Exception:
            self.ddl_label.setText(self.ddl)
            self.ddl_label.setStyleSheet("color:#8E8E93;")

    def _on_toggle(self):
        self.done = not self.done
        if self.done:
            play_ding_sound()
        self._update_display()
        self.toggled.emit(self.todo_id, self.done)

    def _resize_for_text(self):
        # 根据文字行数计算卡片高度
        text_widget_width = 268
        fm = QFontMetrics(self.label.font())
        bounding = fm.boundingRect(
            0, 0, text_widget_width, 10000,
            Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop,
            self.text_content
        )
        text_height = bounding.height()
        if text_height < 22:
            text_height = 22

        text_area_top = 12
        ddl_top = text_area_top + text_height + 12
        bottom_padding = 14

        total_h = ddl_top + 28 + bottom_padding
        if total_h < 72:
            total_h = 72

        # 调整 label 高度
        self.label.setGeometry(54, text_area_top, 268, text_height)
        # 调整 ddl 位置
        if self.ddl_label.text():
            self.ddl_label.setGeometry(54, ddl_top, 240, 28)
            self.ddl_label.setVisible(True)
        else:
            self.ddl_label.setVisible(False)
            total_h = text_area_top + text_height + bottom_padding

        # 更新卡片高度
        inner_h = total_h - 8
        self.card.setGeometry(4, 4, 372, inner_h)
        # 更新自身高度
        self.setFixedHeight(total_h)

    def get_preferred_height(self):
        self._resize_for_text()
        return self.height()

    def _on_remove(self):
        self.removed.emit(self.todo_id)


class TodoPanel(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(420, 600)

        container = QFrame(self)
        container.setGeometry(0, 0, 420, 600)
        container.setStyleSheet(
            "QFrame{background:#F5F7FA;border:1px solid #EBEEF5;border-radius:20px;}"
        )

        title = QLabel("待办事项", container)
        title.setGeometry(28, 18, 200, 34)
        title.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        title.setStyleSheet("color:#1A1A1A;")

        self.count_label = QLabel("", container)
        self.count_label.setGeometry(310, 22, 80, 24)
        self.count_label.setFont(QFont("Microsoft YaHei", 9))
        self.count_label.setStyleSheet("color:#8E8E93;")
        self.count_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        input_bar = QFrame(container)
        input_bar.setGeometry(20, 62, 380, 42)
        input_bar.setStyleSheet(
            "QFrame{background:#FFFFFF;border:1px solid #EBEEF5;"
            "border-radius:21px;}"
        )

        self.input_edit = QLineEdit(input_bar)
        self.input_edit.setGeometry(18, 6, 272, 30)
        self.input_edit.setPlaceholderText("添加新任务...")
        self.input_edit.setFont(QFont("Microsoft YaHei", 9))
        self.input_edit.setStyleSheet(
            "QLineEdit{background:transparent;border:none;padding:0px;"
            "color:#1A1A1A;}"
            "QLineEdit:focus{outline:none;}"
        )
        self.input_edit.returnPressed.connect(self._add_todo)

        add_btn = QPushButton("添加", input_bar)
        add_btn.setGeometry(304, 6, 62, 30)
        add_btn.setCursor(QCursor(Qt.PointingHandCursor))
        add_btn.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        add_btn.setStyleSheet(
            "QPushButton{background:#4A90E2;color:white;border:none;"
            "border-radius:15px;}"
            "QPushButton:hover{background:#3D7ACC;}"
            "QPushButton:pressed{background:#357ABD;}"
        )
        add_btn.clicked.connect(self._add_todo)

        ddl_bar = QFrame(container)
        ddl_bar.setGeometry(20, 114, 380, 48)
        ddl_bar.setStyleSheet("QFrame{background:transparent;}")

        ddl_label = QLabel("ddl", ddl_bar)
        ddl_label.setGeometry(0, 12, 50, 28)
        ddl_label.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        ddl_label.setStyleSheet("color:#636366;")

        self.ddl_edit = QDateEdit(ddl_bar)
        self.ddl_edit.setGeometry(56, 7, 170, 35)
        self.ddl_edit.setCalendarPopup(True)
        today = QDate.currentDate()
        self.ddl_edit.setDate(today)
        self.ddl_edit.setDisplayFormat("yyyy-MM-dd")
        self.ddl_edit.setFont(QFont("Microsoft YaHei", 9))
        self.ddl_edit.setStyleSheet(
            "QDateEdit{background:#FFFFFF;border:1px solid #EBEEF5;"
            "border-radius:14px;padding:0 14px;color:#1A1A1A;"
            "min-width:150px;}"
            "QDateEdit:focus{border:1px solid #4A90E2;}"
        )

        self._calendar = QCalendarWidget()
        self._calendar.setMinimumSize(QSize(260, 220))
        self._calendar.setGridVisible(False)
        self._calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        self._calendar.setHorizontalHeaderFormat(QCalendarWidget.ShortDayNames)
        self._calendar.setFont(QFont("Microsoft YaHei", 9))
        self._calendar.setStyleSheet(
            "QCalendarWidget{background:#FFFFFF;color:#1A1A1A;"
            "border:1px solid #EBEEF5;border-radius:12px;}"
            "QCalendarWidget QWidget#qt_calendar_navigationbar"
            "{background:#F5F7FA;color:#1A1A1A;border:none;"
            "border-top-left-radius:12px;border-top-right-radius:12px;}"
            "QCalendarWidget QToolButton{background:transparent;"
            "color:#1A1A1A;border:none;padding:4px;font-weight:bold;}"
            "QCalendarWidget QToolButton:hover{background:#E8ECF4;"
            "border-radius:6px;}"
            "QCalendarWidget QSpinBox, QCalendarWidget QMenu"
            "{background:#FFFFFF;color:#1A1A1A;"
            "selection-background-color:#4A90E2;selection-color:#FFFFFF;}"
            "QCalendarWidget QAbstractItemView:enabled"
            "{background:#FFFFFF;color:#1A1A1A;selection-background-color:#4A90E2;"
            "selection-color:#FFFFFF;alternate-background-color:#FFFFFF;}"
            "QCalendarWidget QAbstractItemView:item{padding:6px;}"
            "QCalendarWidget QAbstractItemView:item:selected"
            "{background:#4A90E2;color:#FFFFFF;border-radius:6px;}"
            "QCalendarWidget QAbstractItemView:item:hover"
            "{background:#E8ECF4;color:#1A1A1A;border-radius:6px;}"
        )
        self.ddl_edit.setCalendarWidget(self._calendar)

        divider = QFrame(container)
        divider.setGeometry(30, 165, 360, 1)
        divider.setStyleSheet("QFrame{background:#E8E8ED;border:none;}")

        task_title = QLabel("今天", container)
        task_title.setGeometry(30, 175, 80, 22)
        task_title.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))
        task_title.setStyleSheet("color:#636366;")

        self.todo_list = QListWidget(container)
        self.todo_list.setGeometry(20, 203, 380, 385)
        self.todo_list.setStyleSheet(
            "QListWidget{background:transparent;border:none;outline:0;}"
            "QListWidget::item{background:transparent;margin:3px 6px;"
            "padding:0;border-radius:14px;}"
            "QScrollBar:vertical{background:transparent;width:6px;margin:2px;}"
            "QScrollBar::handle:vertical{background:#D1D1D6;border-radius:3px;"
            "min-height:30px;}"
            "QScrollBar::handle:vertical:hover{background:#8E8E93;}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0px;}"
        )
        self.todo_list.setSpacing(0)
        self.todo_list.setFrameShape(QFrame.NoFrame)
        self.todo_list.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.todo_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._build_items()
        self._refresh_count()

    def _build_items(self):
        self.todo_list.clear()
        todos = load_todos()
        if not todos:
            empty = QListWidgetItem()
            empty_widget = QWidget()
            empty_layout = QVBoxLayout(empty_widget)
            empty_layout.setContentsMargins(0, 90, 0, 0)
            empty_layout.setSpacing(10)
            icon_label = QLabel("✓")
            icon_label.setAlignment(Qt.AlignCenter)
            icon_label.setStyleSheet("color:#D0D7DE;")
            icon_label.setFont(QFont("Microsoft YaHei", 24))
            empty_layout.addWidget(icon_label)
            text_label = QLabel("还没有任务")
            text_label.setAlignment(Qt.AlignCenter)
            text_label.setFont(QFont("Microsoft YaHei", 9))
            text_label.setStyleSheet("color:#909399;")
            empty_layout.addWidget(text_label)
            hint_label = QLabel("输入任务后点击添加")
            hint_label.setAlignment(Qt.AlignCenter)
            hint_label.setFont(QFont("Microsoft YaHei", 8))
            hint_label.setStyleSheet("color:#B0B3B8;")
            empty_layout.addWidget(hint_label)
            empty_widget.setLayout(empty_layout)
            empty.setSizeHint(QSize(0, 250))
            empty.setFlags(Qt.NoItemFlags)
            self.todo_list.addItem(empty)
            self.todo_list.setItemWidget(empty, empty_widget)
            return
        for t in todos:
            item = QListWidgetItem()
            widget = TodoItemWidget(
                t.get("id", str(uuid.uuid4())),
                t.get("text", ""),
                t.get("done", False),
                t.get("ddl", None)
            )
            widget.removed.connect(self._remove_todo)
            widget.toggled.connect(self._toggle_todo)
            pref_h = widget.get_preferred_height()
            item.setSizeHint(QSize(0, pref_h))
            self.todo_list.addItem(item)
            self.todo_list.setItemWidget(item, widget)

    def _refresh_count(self):
        todos = load_todos()
        total = len(todos)
        pending = sum(1 for t in todos if not t.get("done", False))
        self.count_label.setText(str(pending) + " / " + str(total))

    def _add_todo(self):
        text = self.input_edit.text().strip()
        if not text:
            return
        todos = load_todos()
        ddl_value = self.ddl_edit.date().toString("yyyy-MM-dd")
        todos.append({
            "id": str(uuid.uuid4()),
            "text": text,
            "done": False,
            "ddl": ddl_value,
            "created_at": datetime.now().isoformat()
        })
        save_todos(todos)
        self.input_edit.clear()
        self._build_items()
        self._refresh_count()
        self.data_changed.emit()

    def _remove_todo(self, todo_id):
        todos = load_todos()
        todos = [t for t in todos if t.get("id") != todo_id]
        save_todos(todos)
        self._build_items()
        self._refresh_count()
        self.data_changed.emit()

    def _toggle_todo(self, todo_id, done):
        todos = load_todos()
        for t in todos:
            if t.get("id") == todo_id:
                t["done"] = done
                break
        save_todos(todos)
        self._refresh_count()
        self.data_changed.emit()

    def popup_at(self, anchor_global, side="right"):
        geo = anchor_global
        if side == "right":
            x = geo.right() + 8
            y = geo.top() - 80
        elif side == "left":
            x = geo.left() - self.width() - 8
            y = geo.top() - 80
        else:
            x = geo.left()
            y = geo.bottom() + 8
        screen = QApplication.primaryScreen().availableGeometry()
        if x + self.width() > screen.right():
            x = screen.right() - self.width()
        if x < screen.left():
            x = screen.left()
        if y + self.height() > screen.bottom():
            y = screen.bottom() - self.height()
        if y < screen.top():
            y = screen.top()
        self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()


class FloatingBall(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(80, 80)
        self.setCursor(QCursor(Qt.PointingHandCursor))

        self.dragging = False
        self.drag_offset = QPoint()
        self.mouse_pressed = False
        self.press_pos = QPoint()
        self.pulse_alpha = 1.0
        self.pulse_dir = -1

        self.panel = TodoPanel()
        self.panel.data_changed.connect(self.update)

        self._move_to_default()
        try:
            self._setup_tray()
        except Exception:
            pass

        self.pulse_timer = QTimer(self)
        self.pulse_timer.timeout.connect(self._pulse_tick)
        self.pulse_count = 0

        QTimer.singleShot(500, self._show_welcome)

    def _setup_tray(self):
        icon_pixmap = QPixmap(64, 64)
        icon_pixmap.fill(Qt.transparent)
        painter = QPainter(icon_pixmap)
        painter.setRenderHint(QPainter.Antialiasing, True)
        gradient = QRadialGradient(32, 28, 40, 32, 28)
        gradient.setColorAt(0.0, QColor(120, 180, 240))
        gradient.setColorAt(0.6, QColor(74, 144, 226))
        gradient.setColorAt(1.0, QColor(40, 100, 180))
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(6, 6, 52, 52)
        painter.end()
        icon = QIcon(icon_pixmap)

        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("待办")
        menu = QMenu()
        show_action = QAction("显示 / 隐藏面板", self)
        show_action.triggered.connect(self._toggle_panel)
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(show_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self._toggle_panel()
            self._flash()

    def _move_to_default(self):
        screen = QApplication.primaryScreen().availableGeometry()
        x = screen.right() - 100
        y = screen.top() + screen.height() // 2 - 40
        self.move(x, y)

    def _show_welcome(self):
        try:
            if hasattr(self, 'tray'):
                self.tray.showMessage(
                    "待办已启动",
                    "点击右侧悬浮球开始管理任务",
                    QSystemTrayIcon.Information,
                    3000
                )
        except Exception:
            pass
        self._flash()

    def _flash(self):
        self.pulse_count = 0
        self.pulse_alpha = 1.0
        self.pulse_dir = -1
        self.pulse_timer.start(80)

    def _pulse_tick(self):
        self.pulse_alpha += 0.15 * self.pulse_dir
        if self.pulse_alpha <= 0.4:
            self.pulse_alpha = 0.4
            self.pulse_dir = 1
        elif self.pulse_alpha >= 1.0:
            self.pulse_alpha = 1.0
            self.pulse_dir = -1
            self.pulse_count += 1
        self.update()
        if self.pulse_count >= 3:
            self.pulse_timer.stop()
            self.pulse_alpha = 1.0
            self.update()

    def _get_pending_count(self):
        todos = load_todos()
        return sum(1 for t in todos if not t.get("done", False))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        shadow_pen = QPen(QColor(0, 0, 0, 30), 3)
        painter.setPen(shadow_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QRect(8, 8, 64, 64))

        alpha_int = int(self.pulse_alpha * 255)
        gradient = QRadialGradient(40, 32, 50, 40, 32)
        gradient.setColorAt(0.0, QColor(140, 200, 255, alpha_int))
        gradient.setColorAt(0.6, QColor(74, 144, 226, alpha_int))
        gradient.setColorAt(1.0, QColor(30, 90, 170, alpha_int))

        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(6, 6, 68, 68)

        painter.setPen(QPen(QColor(255, 255, 255, 200), 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QRect(8, 8, 64, 64))

        painter.setBrush(QBrush(QColor(255, 255, 255, 150)))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QRect(16, 14, 24, 16))

        icon_pen = QPen(QColor(255, 255, 255, 240), 4)
        icon_pen.setCapStyle(Qt.RoundCap)
        painter.setPen(icon_pen)
        painter.drawLine(QPoint(30, 42), QPoint(38, 50))
        painter.drawLine(QPoint(38, 50), QPoint(54, 32))

        count = self._get_pending_count()
        if count > 0:
            badge_text = str(count) if count <= 99 else "99+"
            badge_w = 26 if count <= 9 else 32
            badge_rect = QRect(80 - badge_w - 2, 2, badge_w, 24)
            painter.setBrush(QBrush(QColor("#FF4D4D")))
            painter.setPen(QPen(QColor("white"), 1))
            painter.drawEllipse(badge_rect)
            painter.setFont(QFont("Microsoft YaHei", 9 if count <= 99 else 8, QFont.Bold))
            painter.setPen(QColor("white"))
            painter.drawText(badge_rect, Qt.AlignCenter, badge_text)

        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.mouse_pressed = True
            self.dragging = False
            self.press_pos = event.globalPos()
            self.drag_offset = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.mouse_pressed:
            delta = event.globalPos() - self.press_pos
            if delta.manhattanLength() > 5 or self.dragging:
                self.dragging = True
                self.move(event.globalPos() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.mouse_pressed:
            if self.dragging:
                self._snap_to_edge()
            else:
                self._toggle_panel()
            self.mouse_pressed = False
            self.dragging = False
            event.accept()

    def enterEvent(self, event):
        QTimer.singleShot(200, self._check_hover_show)

    def _check_hover_show(self):
        cursor = QCursor.pos()
        if self.rect().contains(self.mapFromGlobal(cursor)):
            if not self.panel.isVisible():
                self._show_panel()

    def _toggle_panel(self):
        if self.panel.isVisible():
            self.panel.close()
        else:
            self._show_panel()

    def _show_panel(self):
        self.panel._build_items()
        self.panel._refresh_count()
        geo = self.frameGeometry()
        screen = QApplication.primaryScreen().availableGeometry()
        side = "right"
        if geo.right() + 380 > screen.right():
            side = "left"
        self.panel.popup_at(geo, side)

    def _snap_to_edge(self):
        geo = self.frameGeometry()
        screen = QApplication.primaryScreen().availableGeometry()
        center_x = geo.center().x()
        screen_center = screen.center().x()
        if center_x < screen_center:
            new_x = screen.left() + 10
        else:
            new_x = screen.right() - geo.width() - 10
        new_y = max(screen.top() + 10, min(geo.top(), screen.bottom() - geo.height() - 10))
        self.move(new_x, new_y)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        toggle_action = QAction("显示 / 隐藏面板", self)
        toggle_action.triggered.connect(self._toggle_panel)
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(toggle_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        menu.exec_(event.globalPos())


def main():
    try:
        app = QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)
        app.setFont(QFont("Microsoft YaHei", 9))
        ball = FloatingBall()
        ball.show()
        sys.exit(app.exec_())
    except Exception as e:
        error_msg = "Startup failed: {}\n\n{}".format(str(e), traceback.format_exc())
        try:
            temp_app = QApplication.instance()
            if temp_app is None:
                temp_app = QApplication(sys.argv)
            QMessageBox.critical(None, "Startup Error", error_msg)
        except Exception:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
