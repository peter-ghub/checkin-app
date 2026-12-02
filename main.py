# -*- coding: utf-8 -*-
"""
每日打卡 - 安卓版 (Kivy)
========================
功能与桌面版一致:
1. 日历视图展示每月打卡记录
2. 每天打卡一次
3. 中午12点未打卡 -> 弹窗/系统通知提醒(每15分钟重复)
4. 连续打卡 / 累计统计
5. 数据保存在应用用户目录 checkin_data.json

运行(桌面预览): python main.py
打包APK:       buildozer android debug  (详见 README.md)
"""

import json
import os
import calendar
import datetime

from kivy.app import App
from kivy.uix.gridlayout import GridLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.core.text import LabelBase

# ---------- 中文字体探测 (Kivy 默认字体不支持中文) ----------
def _find_cjk_font():
    candidates = [
        "/system/fonts/NotoSansSC-Regular.otf",   # Android
        "/system/fonts/NotoSansCJK-Regular.ttc",  # Android
        "C:/Windows/Fonts/msyh.ttc",              # Windows 微软雅黑
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",  # Linux
        "/System/Library/Fonts/PingFang.ttc",     # macOS
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

FONT_PATH = _find_cjk_font()
if FONT_PATH:
    LabelBase.register(name="CJK", fn_regular=FONT_PATH, fn_bold=FONT_PATH)
    FONT = "CJK"
else:
    FONT = "Roboto"

# ---------- 数据存储 ----------
def data_path():
    from kivy.app import App
    app = App.get_running_app()
    if app:
        return os.path.join(app.user_data_dir, "checkin_data.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkin_data.json")


def load_data():
    p = data_path()
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"records": {}, "notify_enabled": True}


def save_data(data):
    with open(data_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------- 颜色 ----------
GREEN = (0.18, 0.80, 0.44, 1)     # 已打卡
BLUE  = (0.21, 0.46, 0.74, 1)     # 今天
GRAY  = (0.90, 0.91, 0.93, 1)     # 普通日
DARK  = (0.20, 0.20, 0.20, 1)
WHITE = (1, 1, 1, 1)
RED   = (0.91, 0.29, 0.24, 1)


def F(size=14, bold=False):
    return (FONT, size, bold)


class CalendarGrid(GridLayout):
    """月历网格, 由 App 动态填充"""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.cols = 7


class CheckInKivyApp(App):
    title = "每日打卡"

    def build(self):
        self.today = datetime.date.today()
        self.view_year = self.today.year
        self.view_month = self.today.month
        self.data = load_data()
        self.last_remind_ts = 0.0

        root = BoxLayout(orientation="vertical", padding=(12, 14), spacing=8)

        # --- 顶部导航 ---
        nav = BoxLayout(size_hint_y=None, height=48, spacing=6)
        self.month_label = Label(text=self._month_text(), font=F(20, True), color=DARK)
        btn_prev = Button(text="◀", font=F(16), size_hint_x=None, width=60,
                          background_normal="", background_color=(0.87, 0.89, 0.92, 1),
                          color=DARK, on_release=lambda *_: self.change_month(-1))
        btn_next = Button(text="▶", font=F(16), size_hint_x=None, width=60,
                          background_normal="", background_color=(0.87, 0.89, 0.92, 1),
                          color=DARK, on_release=lambda *_: self.change_month(1))
        nav.add_widget(btn_prev)
        nav.add_widget(self.month_label)
        nav.add_widget(btn_next)
        root.add_widget(nav)

        # --- 星期表头 ---
        week = GridLayout(cols=7, size_hint_y=None, height=28)
        for i, w in enumerate(["一", "二", "三", "四", "五", "六", "日"]):
            week.add_widget(Label(text=w, font=F(13, True),
                                  color=RED if i >= 5 else (0.33, 0.33, 0.33, 1)))
        root.add_widget(week)

        # --- 日历格子 ---
        self.cal = CalendarGrid()
        root.add_widget(self.cal)

        # --- 统计 ---
        self.streak_label = Label(font=F(15), color=DARK, size_hint_y=None, height=30)
        root.add_widget(self.streak_label)

        # --- 打卡按钮 ---
        self.btn = Button(text="今日打卡", font=F(18, True),
                          background_normal="", background_color=GREEN,
                          color=WHITE, size_hint_y=None, height=64,
                          on_release=self.do_check_in)
        root.add_widget(self.btn)

        # --- 提醒开关 + 状态 ---
        bottom = BoxLayout(size_hint_y=None, height=36, spacing=6)
        self.notify_btn = Button(font=F(13), size_hint_x=None, width=120,
                                 background_normal="", color=WHITE,
                                 on_release=self.toggle_notify)
        bottom.add_widget(self.notify_btn)
        self.status_label = Label(font=F(12), color=(0.53, 0.53, 0.53, 1))
        bottom.add_widget(self.status_label)
        root.add_widget(bottom)

        # 渲染 + 状态
        self.refresh()
        # 每60秒检查一次是否需要提醒; 启动2秒后也先查一次
        Clock.schedule_once(lambda *_: self.check_reminder(), 2)
        Clock.schedule_interval(lambda dt: self.check_reminder(), 60)
        return root

    # ---------- 月份导航 ----------
    def _month_text(self):
        return f"{self.view_year}年{self.view_month}月"

    def change_month(self, delta):
        m = self.view_month + delta
        if m < 1:
            m, self.view_year = 12, self.view_year - 1
        elif m > 12:
            m, self.view_year = 1, self.view_year + 1
        self.view_month = m
        self.refresh()

    # ---------- 界面刷新 ----------
    def refresh(self):
        self.month_label.text = self._month_text()
        g = self.cal
        g.clear_widgets()

        first_weekday = calendar.weekday(self.view_year, self.view_month, 1)  # 周一=0
        days_in_month = calendar.monthrange(self.view_year, self.view_month)[1]
        today_str = datetime.date.today().strftime("%Y-%m-%d")
        records = self.data.get("records", {})

        for _ in range(first_weekday):
            g.add_widget(Label(text=""))

        for day in range(1, days_in_month + 1):
            date_str = f"{self.view_year:04d}-{self.view_month:02d}-{day:02d}"
            if date_str in records:
                cell = Label(text=f"{day} ✓", font=F(13, True), color=GREEN)
            elif date_str == today_str:
                cell = Label(text=f"{day} 今", font=F(13, True), color=BLUE)
            else:
                cell = Label(text=str(day), font=F(13), color=DARK)
            g.add_widget(cell)

        self._update_streak()
        self._update_today_status()

    def _update_today_status(self):
        date_str = datetime.date.today().strftime("%Y-%m-%d")
        if date_str in self.data.get("records", {}):
            self.btn.text = "今日已打卡 ✓"
            self.btn.background_color = (0.59, 0.65, 0.65, 1)
            self.btn.disabled = True
            self.status_label.text = f"打卡时间: {self.data['records'][date_str]}"
        else:
            self.btn.text = "今日打卡"
            self.btn.background_color = GREEN
            self.btn.disabled = False
            self.status_label.text = "今天还没有打卡哦"
        self._update_notify_btn()

    def _update_streak(self):
        records = self.data.get("records", {})
        streak, d = 0, datetime.date.today()
        if d.strftime("%Y-%m-%d") not in records:
            d -= datetime.timedelta(days=1)
        while d.strftime("%Y-%m-%d") in records:
            streak += 1
            d -= datetime.timedelta(days=1)
        self.streak_label.text = f"连续打卡 {streak} 天    累计 {len(records)} 天"

    def _update_notify_btn(self):
        if self.data.get("notify_enabled", True):
            self.notify_btn.text = "提醒:开"
            self.notify_btn.background_color = BLUE
        else:
            self.notify_btn.text = "提醒:关"
            self.notify_btn.background_color = (0.59, 0.65, 0.65, 1)

    # ---------- 打卡 ----------
    def do_check_in(self, *_):
        date_str = datetime.date.today().strftime("%Y-%m-%d")
        if date_str in self.data.get("records", {}):
            self.show_popup("提示", "今天已经打过卡啦!")
            return
        now = datetime.datetime.now()
        self.data.setdefault("records", {})[date_str] = now.strftime("%H:%M:%S")
        save_data(self.data)
        self.today = datetime.date.today()
        self.view_year, self.view_month = self.today.year, self.today.month
        self.refresh()
        self.show_popup("打卡成功", f"今日 {now.strftime('%H:%M')} 打卡成功,继续保持!")

    # ---------- 提醒开关 ----------
    def toggle_notify(self, *_):
        self.data["notify_enabled"] = not self.data.get("notify_enabled", True)
        save_data(self.data)
        self._update_notify_btn()

    # ---------- 12点未打卡提醒 ----------
    def check_reminder(self, *args):
        if not self.data.get("notify_enabled", True):
            return
        now = datetime.datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        if now.hour >= 12 and date_str not in self.data.get("records", {}):
            # 每15分钟最多弹一次
            if now.timestamp() - self.last_remind_ts >= 15 * 60:
                self.last_remind_ts = now.timestamp()
                self._fire_reminder()

    def _fire_reminder(self):
        """安卓上优先发系统通知; 桌面预览时用弹窗"""
        try:
            from plyer import notification
            notification.notify(
                title="打卡提醒",
                message="今天中午已过,你还没有打卡哦!别忘了完成任务~",
                timeout=10,
            )
        except Exception:
            self.show_popup("打卡提醒",
                            "今天中午已过,你还没有打卡哦!\n别忘了完成任务~")

    def show_popup(self, title, msg):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        content.add_widget(Label(text=msg, font=F(14), color=DARK))
        btn = Button(text="好的", font=F(14), size_hint_y=None, height=44,
                     background_normal="", background_color=GREEN, color=WHITE)
        content.add_widget(btn)
        popup = Popup(title=title, content=content, size_hint=(0.8, 0.4),
                      title_font=F(15, True))
        btn.bind(on_release=popup.dismiss)
        popup.open()


if __name__ == "__main__":
    CheckInKivyApp().run()
