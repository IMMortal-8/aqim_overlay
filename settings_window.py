"""Sleek dark Arabic RTL dashboard & settings window for Aqim Overlay."""

from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QPushButton,
    QSlider,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from aqim_overlay.config import CALC_METHODS, CITIES, PRAYER_KEYS, PRAYER_NAMES_AR, AppConfig
from aqim_overlay.overlay_widget import format_countdown
from aqim_overlay.prayer_times import PrayerSnapshot

_DARK_QSS = """
QMainWindow, QWidget#RootWidget {
    background-color: #0D1218;
    color: #E6EDF3;
    font-family: "Segoe UI";
    font-size: 13px;
}
QFrame#HeaderCard, QFrame#PreviewBar, QGroupBox {
    background-color: #151C24;
    border: 1px solid #24303D;
    border-radius: 12px;
}
QGroupBox {
    margin-top: 14px;
    padding: 16px 14px 12px 14px;
    font-weight: bold;
    color: #A7F3D0;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top right;
    right: 12px;
    padding: 0 6px;
    background-color: #0D1218;
}
QTabWidget::pane {
    border: 1px solid #24303D;
    border-radius: 10px;
    background-color: #11171E;
    padding: 10px;
}
QTabBar::tab {
    background-color: #151C24;
    color: #94A3B8;
    border: 1px solid #24303D;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 16px;
    margin-left: 4px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #10B981;
    color: #062118;
    border-color: #10B981;
}
QTabBar::tab:hover:!selected {
    background-color: #1C2632;
    color: #E2E8F0;
}
QPushButton {
    background-color: #1E2936;
    color: #E6EDF3;
    border: 1px solid #2D3B4B;
    border-radius: 8px;
    padding: 7px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #273545;
    border-color: #3B4E63;
}
QPushButton#PrimaryBtn {
    background-color: #10B981;
    color: #052016;
    border: none;
}
QPushButton#PrimaryBtn:hover {
    background-color: #34D399;
}
QPushButton#WarningBtn {
    background-color: #332411;
    color: #FBBF24;
    border: 1px solid #784B14;
}
QPushButton#WarningBtn:hover {
    background-color: #463116;
}
QPushButton#UrgentBtn {
    background-color: #35181C;
    color: #F87171;
    border: 1px solid #7F262C;
}
QPushButton#UrgentBtn:hover {
    background-color: #4A2026;
}
QComboBox, QSpinBox, QDoubleSpinBox {
    background-color: #0D1218;
    color: #E6EDF3;
    border: 1px solid #2D3B4B;
    border-radius: 7px;
    padding: 5px 10px;
    min-height: 24px;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #151C24;
    color: #E6EDF3;
    selection-background-color: #10B981;
    selection-color: #052016;
    border: 1px solid #2D3B4B;
}
QTableWidget {
    background-color: #151C24;
    alternate-background-color: #19222C;
    gridline-color: #222D3A;
    border: 1px solid #24303D;
    border-radius: 8px;
    selection-background-color: #1B3A32;
}
QHeaderView::section {
    background-color: #1A232D;
    color: #94A3B8;
    padding: 7px;
    border: none;
    border-bottom: 1px solid #24303D;
    font-weight: bold;
}
QCheckBox {
    spacing: 8px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #3B4E63;
    background-color: #0D1218;
}
QCheckBox::indicator:checked {
    background-color: #10B981;
    border-color: #10B981;
}
QSlider::groove:horizontal {
    height: 6px;
    background: #24303D;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
    background: #10B981;
}
QLabel#MutedLabel {
    color: #94A3B8;
    font-size: 12px;
}
QLabel#HeroCountdown {
    color: #34D399;
    font-size: 22px;
    font-weight: bold;
}
"""


class SettingsWindow(QMainWindow):
    config_changed = Signal()
    test_preview_requested = Signal(str)  # "pre_adhan" | "adhan" | "iqamah_urgent" | "clear"
    dismiss_current_requested = Signal()
    refresh_times_requested = Signal()
    test_sound_requested = Signal(bool)  # urgent=False/True
    quit_requested = Signal()

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self._loading = False
        self._first_hide_notified = False

        self.setWindowTitle("أَقِمْ — تذكير الصلاة للاعبين")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.resize(740, 620)
        self.setMinimumSize(660, 560)
        self.setStyleSheet(_DARK_QSS)

        root = QWidget()
        root.setObjectName("RootWidget")
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(16, 16, 16, 14)
        main_layout.setSpacing(12)

        main_layout.addWidget(self._build_header())
        main_layout.addWidget(self._build_preview_bar())

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_times_tab(), "المواقيت اليوم")
        self.tabs.addTab(self._build_overlay_tab(), "المظهر والأوفرلاي")
        self.tabs.addTab(self._build_location_tab(), "المدينة والإقامة")
        self.tabs.addTab(self._build_sound_tab(), "الصوت والاختصارات")
        main_layout.addWidget(self.tabs, 1)

        footer = QHBoxLayout()
        self.source_label = QLabel("المصدر: حساب فلكي محلي")
        self.source_label.setObjectName("MutedLabel")
        footer.addWidget(self.source_label)
        footer.addStretch()

        hide_btn = QPushButton("تصغير إلى شريط النظام (Tray)")
        hide_btn.clicked.connect(self.hide)
        footer.addWidget(hide_btn)

        quit_btn = QPushButton("إغلاق التطبيق نهائياً")
        quit_btn.setObjectName("UrgentBtn")
        quit_btn.clicked.connect(self.quit_requested.emit)
        footer.addWidget(quit_btn)
        main_layout.addLayout(footer)

        self.load_from_config()

    def _build_header(self) -> QFrame:
        card = QFrame()
        card.setObjectName("HeaderCard")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)

        right_col = QVBoxLayout()
        title = QLabel("أَقِمْ — تذكير الصلاة داخل الألعاب")
        title.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        right_col.addWidget(title)

        self.hero_sub = QLabel("أوفرلاي خفيف يذكّرك قبل الأذان وقبل الإقامة بدون ما يطلعك من القيم")
        self.hero_sub.setObjectName("MutedLabel")
        right_col.addWidget(self.hero_sub)
        layout.addLayout(right_col, 1)

        left_col = QVBoxLayout()
        left_col.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.hero_countdown = QLabel("--:--:--")
        self.hero_countdown.setObjectName("HeroCountdown")
        self.hero_countdown.setAlignment(Qt.AlignmentFlag.AlignLeft)
        left_col.addWidget(self.hero_countdown)

        self.master_toggle = QCheckBox("تفعيل الأوفرلاي")
        self.master_toggle.stateChanged.connect(self._on_any_setting_changed)
        left_col.addWidget(self.master_toggle)
        layout.addLayout(left_col)
        return card

    def _build_preview_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("PreviewBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        lbl = QLabel("معاينة فورية على الشاشة:")
        lbl.setObjectName("MutedLabel")
        layout.addWidget(lbl)

        btn_pre = QPushButton("قبل الأذان (5د)")
        btn_pre.clicked.connect(lambda: self.test_preview_requested.emit("pre_adhan"))
        layout.addWidget(btn_pre)

        btn_adhan = QPushButton("تنبيه الأذان")
        btn_adhan.setObjectName("WarningBtn")
        btn_adhan.clicked.connect(lambda: self.test_preview_requested.emit("adhan"))
        layout.addWidget(btn_adhan)

        btn_urgent = QPushButton("الحق! قبل الإقامة (5د)")
        btn_urgent.setObjectName("UrgentBtn")
        btn_urgent.clicked.connect(lambda: self.test_preview_requested.emit("iqamah_urgent"))
        layout.addWidget(btn_urgent)

        btn_clear = QPushButton("إنهاء المعاينة")
        btn_clear.clicked.connect(lambda: self.test_preview_requested.emit("clear"))
        layout.addWidget(btn_clear)
        layout.addStretch()
        return bar

    def _build_times_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        self.times_table = QTableWidget(5, 4)
        self.times_table.setHorizontalHeaderLabels(["الصلاة", "وقت الأذان", "وقت الإقامة", "الحالة"])
        self.times_table.verticalHeader().setVisible(False)
        self.times_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.times_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.times_table.setAlternatingRowColors(True)
        header = self.times_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for row in range(5):
            self.times_table.setRowHeight(row, 38)
        layout.addWidget(self.times_table, 1)

        actions = QHBoxLayout()
        refresh_btn = QPushButton("تحديث المواقيت الآن")
        refresh_btn.setObjectName("PrimaryBtn")
        refresh_btn.clicked.connect(self.refresh_times_requested.emit)
        actions.addWidget(refresh_btn)

        dismiss_btn = QPushButton("صليت / إخفاء تنبيه الصلاة الحالية (Ctrl+Alt+S)")
        dismiss_btn.clicked.connect(self.dismiss_current_requested.emit)
        actions.addWidget(dismiss_btn)
        actions.addStretch()
        layout.addLayout(actions)
        return tab

    def _build_overlay_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        grp_behavior = QGroupBox("سلوك الظهور والموضع")
        form = QFormLayout(grp_behavior)
        form.setSpacing(10)

        self.display_mode_combo = QComboBox()
        self.display_mode_combo.addItem("ذكي (يظهر عند التنبيهات وآخر دقائق الإقامة)", "smart")
        self.display_mode_combo.addItem("شريط مصغّر دائم + بطاقة عند التنبيه", "always_pill")
        self.display_mode_combo.addItem("تنبيهات مؤقتة فقط (Toast)", "toast_only")
        self.display_mode_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        form.addRow("نمط العرض:", self.display_mode_combo)

        self.position_combo = QComboBox()
        self.position_combo.addItem("أعلى اليمين", "top_right")
        self.position_combo.addItem("أعلى اليسار", "top_left")
        self.position_combo.addItem("أعلى المنتصف", "top_center")
        self.position_combo.addItem("أسفل اليمين", "bottom_right")
        self.position_combo.addItem("أسفل اليسار", "bottom_left")
        self.position_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        form.addRow("زاوية الشاشة:", self.position_combo)

        margins_row = QHBoxLayout()
        self.margin_x_spin = QSpinBox()
        self.margin_x_spin.setRange(0, 300)
        self.margin_x_spin.setSuffix(" px")
        self.margin_x_spin.valueChanged.connect(self._on_any_setting_changed)
        self.margin_y_spin = QSpinBox()
        self.margin_y_spin.setRange(0, 300)
        self.margin_y_spin.setSuffix(" px")
        self.margin_y_spin.valueChanged.connect(self._on_any_setting_changed)
        margins_row.addWidget(QLabel("أفقي:"))
        margins_row.addWidget(self.margin_x_spin)
        margins_row.addSpacing(12)
        margins_row.addWidget(QLabel("عمودي:"))
        margins_row.addWidget(self.margin_y_spin)
        margins_row.addStretch()
        form.addRow("الهوامش من الحافة:", margins_row)
        layout.addWidget(grp_behavior)

        grp_style = QGroupBox("الشكل والشفافية والأسلوب")
        style_form = QFormLayout(grp_style)
        style_form.setSpacing(10)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("زجاجي داكن (Glass Dark)", "glass_dark")
        self.theme_combo.addItem("زمردي ليلي (Emerald Night)", "emerald_night")
        self.theme_combo.addItem("شفاف خفيف (Minimal)", "minimal")
        self.theme_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        style_form.addRow("الثيم:", self.theme_combo)

        self.scale_combo = QComboBox()
        self.scale_combo.addItem("صغير (مدمج)", "small")
        self.scale_combo.addItem("متوسط (موصى به)", "medium")
        self.scale_combo.addItem("كبير (واضح جداً)", "large")
        self.scale_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        style_form.addRow("حجم الأوفرلاي:", self.scale_combo)

        op_row = QHBoxLayout()
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(45, 100)
        self.opacity_slider.valueChanged.connect(self._on_opacity_moved)
        self.opacity_value_lbl = QLabel("92%")
        self.opacity_value_lbl.setMinimumWidth(42)
        op_row.addWidget(self.opacity_slider, 1)
        op_row.addWidget(self.opacity_value_lbl)
        style_form.addRow("الشفافية:", op_row)

        self.tone_combo = QComboBox()
        self.tone_combo.addItem("ودي للاعبين (لا تدخل قيم جديد / الحق!)", "gamer")
        self.tone_combo.addItem("رسمي هادئ", "classic")
        self.tone_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        style_form.addRow("أسلوب الرسائل:", self.tone_combo)

        layout.addWidget(grp_style)
        layout.addStretch()
        return tab

    def _build_location_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        grp_loc = QGroupBox("المدينة وطريقة الحساب")
        loc_form = QFormLayout(grp_loc)

        self.city_combo = QComboBox()
        for c in CITIES:
            self.city_combo.addItem(f"{c.name_ar} — {c.country_ar}", c.key)
        self.city_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        loc_form.addRow("المدينة:", self.city_combo)

        self.custom_coords_cb = QCheckBox("استخدام إحداثيات مخصصة (خط العرض / الطول)")
        self.custom_coords_cb.stateChanged.connect(self._on_custom_coords_toggled)
        loc_form.addRow(self.custom_coords_cb)

        coords_row = QHBoxLayout()
        self.lat_spin = QDoubleSpinBox()
        self.lat_spin.setRange(-90.0, 90.0)
        self.lat_spin.setDecimals(4)
        self.lat_spin.valueChanged.connect(self._on_any_setting_changed)
        self.lon_spin = QDoubleSpinBox()
        self.lon_spin.setRange(-180.0, 180.0)
        self.lon_spin.setDecimals(4)
        self.lon_spin.valueChanged.connect(self._on_any_setting_changed)
        self.tz_spin = QDoubleSpinBox()
        self.tz_spin.setRange(-12.0, 14.0)
        self.tz_spin.setSingleStep(0.5)
        self.tz_spin.valueChanged.connect(self._on_any_setting_changed)
        coords_row.addWidget(QLabel("Lat:"))
        coords_row.addWidget(self.lat_spin)
        coords_row.addWidget(QLabel("Lon:"))
        coords_row.addWidget(self.lon_spin)
        coords_row.addWidget(QLabel("UTC:"))
        coords_row.addWidget(self.tz_spin)
        loc_form.addRow("الإحداثيات:", coords_row)

        self.method_combo = QComboBox()
        for k, meta in CALC_METHODS.items():
            self.method_combo.addItem(str(meta["name_ar"]), k)
        self.method_combo.currentIndexChanged.connect(self._on_any_setting_changed)
        loc_form.addRow("طريقة الحساب:", self.method_combo)

        self.online_api_cb = QCheckBox("المزامنة التلقائية عبر الإنترنت (Aladhan API) مع حفظ يومي أوفلاين")
        self.online_api_cb.stateChanged.connect(self._on_any_setting_changed)
        loc_form.addRow(self.online_api_cb)
        layout.addWidget(grp_loc)

        grp_iqamah = QGroupBox("دقائق الإقامة بعد الأذان وأوقات التذكير")
        iq_layout = QVBoxLayout(grp_iqamah)

        iq_grid = QGridLayout()
        self.iqamah_spins: Dict[str, QSpinBox] = {}
        for idx, key in enumerate(PRAYER_KEYS):
            lbl = QLabel(PRAYER_NAMES_AR[key])
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            spin = QSpinBox()
            spin.setRange(1, 60)
            spin.setSuffix(" د")
            spin.valueChanged.connect(self._on_any_setting_changed)
            self.iqamah_spins[key] = spin
            iq_grid.addWidget(lbl, 0, idx)
            iq_grid.addWidget(spin, 1, idx)
        iq_layout.addLayout(iq_grid)

        triggers_grid = QGridLayout()
        self.cb_pre_adhan_10 = QCheckBox("قبل الأذان بـ 10 دقائق")
        self.cb_pre_adhan_5 = QCheckBox("قبل الأذان بـ 5 دقائق")
        self.cb_at_adhan = QCheckBox("عند الأذان مباشرة")
        self.cb_pre_iqamah_10 = QCheckBox("قبل الإقامة بـ 10 دقائق")
        self.cb_pre_iqamah_5 = QCheckBox("قبل الإقامة بـ 5 دقائق (الحق!)")
        self.cb_pre_iqamah_2 = QCheckBox("قبل الإقامة بدقيقتين")
        for cb in (
            self.cb_pre_adhan_10,
            self.cb_pre_adhan_5,
            self.cb_at_adhan,
            self.cb_pre_iqamah_10,
            self.cb_pre_iqamah_5,
            self.cb_pre_iqamah_2,
        ):
            cb.stateChanged.connect(self._on_any_setting_changed)

        triggers_grid.addWidget(self.cb_pre_adhan_10, 0, 0)
        triggers_grid.addWidget(self.cb_pre_adhan_5, 0, 1)
        triggers_grid.addWidget(self.cb_at_adhan, 0, 2)
        triggers_grid.addWidget(self.cb_pre_iqamah_10, 1, 0)
        triggers_grid.addWidget(self.cb_pre_iqamah_5, 1, 1)
        triggers_grid.addWidget(self.cb_pre_iqamah_2, 1, 2)
        iq_layout.addLayout(triggers_grid)

        sticky_row = QHBoxLayout()
        sticky_row.addWidget(QLabel("تثبيت بطاقة العد التنازلي في النمط الذكي خلال آخر:"))
        self.sticky_spin = QSpinBox()
        self.sticky_spin.setRange(0, 20)
        self.sticky_spin.setSuffix(" دقائق قبل الإقامة")
        self.sticky_spin.valueChanged.connect(self._on_any_setting_changed)
        sticky_row.addWidget(self.sticky_spin)
        sticky_row.addStretch()
        iq_layout.addLayout(sticky_row)

        layout.addWidget(grp_iqamah)
        layout.addStretch()
        return tab

    def _build_sound_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        grp_audio = QGroupBox("التنبيه الصوتي والتشغيل")
        audio_layout = QVBoxLayout(grp_audio)

        self.sound_cb = QCheckBox("تشغيل نغمة هادئة عند التذكير (بدون إزعاج أو سرقة الفوكس)")
        self.sound_cb.stateChanged.connect(self._on_any_setting_changed)
        audio_layout.addWidget(self.sound_cb)

        sound_btns = QHBoxLayout()
        btn_gentle = QPushButton("تجربة النغمة الهادئة")
        btn_gentle.clicked.connect(lambda: self.test_sound_requested.emit(False))
        btn_urgent = QPushButton("تجربة نغمة (الحق!)")
        btn_urgent.clicked.connect(lambda: self.test_sound_requested.emit(True))
        sound_btns.addWidget(btn_gentle)
        sound_btns.addWidget(btn_urgent)
        sound_btns.addStretch()
        audio_layout.addLayout(sound_btns)

        self.startup_cb = QCheckBox("تشغيل تلقائي في الخلفية عند إقلاع ويندوز")
        self.startup_cb.stateChanged.connect(self._on_any_setting_changed)
        audio_layout.addWidget(self.startup_cb)

        self.start_min_cb = QCheckBox("بدء التشغيل مصغراً في شريط النظام (Tray)")
        self.start_min_cb.stateChanged.connect(self._on_any_setting_changed)
        audio_layout.addWidget(self.start_min_cb)
        layout.addWidget(grp_audio)

        grp_keys = QGroupBox("اختصارات الكيبورد العالمية (تعمل حتى وأنت داخل اللعبة)")
        keys_layout = QFormLayout(grp_keys)
        keys_layout.addRow("Ctrl + Alt + P :", QLabel("إظهار أو إخفاء الأوفرلاي فوراً"))
        keys_layout.addRow("Ctrl + Alt + S :", QLabel("صليت / إخفاء تنبيه الصلاة الحالية"))
        layout.addWidget(grp_keys)

        grp_tip = QGroupBox("نصيحة مهمة للألعاب")
        tip_layout = QVBoxLayout(grp_tip)
        tip = QLabel(
            "الأوفرلاي مصمم ليكون شفاف للماوس (Click-Through) ولا يسرق التحكم من اللعبة أبداً.\n"
            "لأفضل ظهور فوق كل الألعاب، اضبط اللعبة على وضع (ملء الشاشة بلا حدود / Borderless Windowed) "
            "بدل Exclusive Fullscreen."
        )
        tip.setWordWrap(True)
        tip.setObjectName("MutedLabel")
        tip_layout.addWidget(tip)
        layout.addWidget(grp_tip)
        layout.addStretch()
        return tab

    def _on_custom_coords_toggled(self) -> None:
        enabled = self.custom_coords_cb.isChecked()
        self.lat_spin.setEnabled(enabled)
        self.lon_spin.setEnabled(enabled)
        self.tz_spin.setEnabled(enabled)
        self.city_combo.setEnabled(not enabled)
        self._on_any_setting_changed()

    def _on_opacity_moved(self, val: int) -> None:
        self.opacity_value_lbl.setText(f"{val}%")
        self._on_any_setting_changed()

    def load_from_config(self) -> None:
        self._loading = True
        try:
            c = self.config
            self.master_toggle.setChecked(c.overlay_enabled)

            self._set_combo_data(self.display_mode_combo, c.display_mode)
            self._set_combo_data(self.position_combo, c.position)
            self.margin_x_spin.setValue(c.margin_x)
            self.margin_y_spin.setValue(c.margin_y)
            self._set_combo_data(self.theme_combo, c.theme)
            self._set_combo_data(self.scale_combo, c.scale)
            op_pct = int(round(c.opacity * 100))
            self.opacity_slider.setValue(op_pct)
            self.opacity_value_lbl.setText(f"{op_pct}%")
            self._set_combo_data(self.tone_combo, c.message_tone)

            self._set_combo_data(self.city_combo, c.city_key)
            self.custom_coords_cb.setChecked(c.use_custom_coords)
            self.lat_spin.setValue(c.custom_lat)
            self.lon_spin.setValue(c.custom_lon)
            self.tz_spin.setValue(c.custom_tz_offset)
            self.lat_spin.setEnabled(c.use_custom_coords)
            self.lon_spin.setEnabled(c.use_custom_coords)
            self.tz_spin.setEnabled(c.use_custom_coords)
            self.city_combo.setEnabled(not c.use_custom_coords)
            self._set_combo_data(self.method_combo, c.calc_method)
            self.online_api_cb.setChecked(c.use_online_api)

            for k, spin in self.iqamah_spins.items():
                spin.setValue(int(c.iqamah_offsets.get(k, 20)))

            self.cb_pre_adhan_10.setChecked(10 in c.pre_adhan_minutes)
            self.cb_pre_adhan_5.setChecked(5 in c.pre_adhan_minutes)
            self.cb_at_adhan.setChecked(c.notify_at_adhan)
            self.cb_pre_iqamah_10.setChecked(10 in c.pre_iqamah_minutes)
            self.cb_pre_iqamah_5.setChecked(5 in c.pre_iqamah_minutes)
            self.cb_pre_iqamah_2.setChecked(2 in c.pre_iqamah_minutes)
            self.sticky_spin.setValue(c.sticky_last_minutes)

            self.sound_cb.setChecked(c.sound_enabled)
            self.startup_cb.setChecked(c.startup_with_windows)
            self.start_min_cb.setChecked(c.start_minimized)
        finally:
            self._loading = False

    def _on_any_setting_changed(self) -> None:
        if self._loading:
            return
        c = self.config
        c.overlay_enabled = self.master_toggle.isChecked()
        c.display_mode = str(self.display_mode_combo.currentData())
        c.position = str(self.position_combo.currentData())
        c.margin_x = int(self.margin_x_spin.value())
        c.margin_y = int(self.margin_y_spin.value())
        c.theme = str(self.theme_combo.currentData())
        c.scale = str(self.scale_combo.currentData())
        c.opacity = self.opacity_slider.value() / 100.0
        c.message_tone = str(self.tone_combo.currentData())

        c.city_key = str(self.city_combo.currentData())
        c.use_custom_coords = self.custom_coords_cb.isChecked()
        c.custom_lat = float(self.lat_spin.value())
        c.custom_lon = float(self.lon_spin.value())
        c.custom_tz_offset = float(self.tz_spin.value())
        c.calc_method = str(self.method_combo.currentData())
        c.use_online_api = self.online_api_cb.isChecked()

        for k, spin in self.iqamah_spins.items():
            c.iqamah_offsets[k] = int(spin.value())

        pre_a = []
        if self.cb_pre_adhan_10.isChecked():
            pre_a.append(10)
        if self.cb_pre_adhan_5.isChecked():
            pre_a.append(5)
        c.pre_adhan_minutes = sorted(pre_a, reverse=True)
        c.notify_at_adhan = self.cb_at_adhan.isChecked()

        pre_i = []
        if self.cb_pre_iqamah_10.isChecked():
            pre_i.append(10)
        if self.cb_pre_iqamah_5.isChecked():
            pre_i.append(5)
        if self.cb_pre_iqamah_2.isChecked():
            pre_i.append(2)
        c.pre_iqamah_minutes = sorted(pre_i, reverse=True)
        c.sticky_last_minutes = int(self.sticky_spin.value())

        c.sound_enabled = self.sound_cb.isChecked()
        c.startup_with_windows = self.startup_cb.isChecked()
        c.start_minimized = self.start_min_cb.isChecked()

        c.save()
        self.config_changed.emit()

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def update_snapshot(self, snap: PrayerSnapshot, source_text: str, city_name: str) -> None:
        self.source_label.setText(f"المدينة: {city_name}  •  المصدر: {source_text}")
        self.hero_countdown.setText(format_countdown(snap.seconds_remaining))
        self.hero_sub.setText(f"{snap.target_label} — {snap.message_text}")

        for row, entry in enumerate(snap.today_entries):
            if snap.now < entry.adhan:
                status = "قادمة"
            elif snap.now <= entry.iqamah:
                status = "بين الأذان والإقامة"
            else:
                status = "انتهت"

            items = [
                QTableWidgetItem(entry.name_ar),
                QTableWidgetItem(entry.adhan.strftime("%I:%M %p").replace("AM", "ص").replace("PM", "م")),
                QTableWidgetItem(entry.iqamah.strftime("%I:%M %p").replace("AM", "ص").replace("PM", "م")),
                QTableWidgetItem(status),
            ]
            for col, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.times_table.setItem(row, col, item)

    def closeEvent(self, event: QCloseEvent) -> None:
        # Hide to tray instead of quitting
        event.ignore()
        self.hide()
