# -*- coding: utf-8 -*-
"""
每日打卡 - 安卓版 (Kivy)
========================
功能:
1. 日历视图展示每月打卡记录
2. 每天打卡一次, 显示打卡时间
3. 中午 12 点未打卡 -> 通知提醒(每 15 分钟一次, 可开关)
4. 连续打卡 / 累计统计
5. 数据保存在应用用户目录 checkin_data.json

运行(桌面预览): python main.py
打包APK:       buildozer android debug  (详见 README.md)
"""

import os
import json
import math
import calendar
import datetime
import tempfile

from kivy.app import App
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget
from kivy.utils import platform

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------- 中文字体探测 (Kivy 默认字体不支持中文) ----------
def _find_cjk_font():
    candidates = [
        os.path.join(BASE_DIR, "assets", "fonts", "cjk.ttf"),  # 自带字体优先
    ]
    if platform == "android":
        candidates += [
            "/system/fonts/NotoSansCJK-Regular.ttc",
            "/system/fonts/NotoSansCJKsc-Regular.otf",
            "/system/fonts/NotoSansSC-Regular.otf",
            "/system/fonts/DroidSansFallback.ttf",
            "/system/fonts/DroidSansFallbackFull.ttf",
        ]
    elif platform == "win":
        candidates += [
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
        ]
    elif platform == "macosx":
        candidates += [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
        ]
    else:
        candidates += [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


FONT_NAME = "Roboto"
_FONT_PATH = _find_cjk_font()
if _FONT_PATH:
    try:
        LabelBase.register(name="CJK", fn_regular=_FONT_PATH, fn_bold=_FONT_PATH)
        FONT_NAME = "CJK"
    except Exception:
        FONT_NAME = "Roboto"


# ---------- 配色 ----------
BG = (0.957, 0.965, 0.976, 1)        # 页面底色 #F4F6F9
CARD = (1, 1, 1, 1)                  # 卡片白
PRIMARY = (0.145, 0.769, 0.478, 1)   # 主色 绿 #25C47A
PRIMARY_D = (0.086, 0.647, 0.396, 1)
PRIMARY_L = (0.898, 0.976, 0.941, 1)  # 浅绿
TEXT = (0.129, 0.165, 0.216, 1)      # 主文字
SUB = (0.541, 0.584, 0.655, 1)       # 次文字
BLUE = (0.220, 0.510, 0.980, 1)      # 今天
RED = (0.937, 0.388, 0.380, 1)       # 周末
CELL_BG = (0.976, 0.980, 0.988, 1)   # 普通日期格
DONE_BG = PRIMARY
GREY_BG = (0.902, 0.918, 0.941, 1)


# ---------- 绘制工具 ----------
def paint_bg(w, color, radius=dp(12), border=None, border_w=dp(1.4)):
    """给任意 widget 画一个圆角背景 (可选描边)"""
    w._bg_c = Color(*color)
    w._bg_r = RoundedRectangle(radius=[radius], pos=w.pos, size=w.size)
    w.canvas.before.add(w._bg_c)
    w.canvas.before.add(w._bg_r)
    w._bd_l = None
    if border:
        w._bd_c = Color(*border)
        w._bd_l = Line(width=border_w)
        w.canvas.before.add(w._bd_c)
        w.canvas.before.add(w._bd_l)

    def _sync(*_):
        w._bg_r.pos = w.pos
        w._bg_r.size = w.size
        if w._bd_l is not None:
            w._bd_l.rounded_rectangle = (w.x, w.y, w.width, w.height, radius)

    w.bind(pos=_sync, size=_sync)
    _sync()
    return w


def set_bg_color(w, color):
    if hasattr(w, "_bg_c"):
        w._bg_c.rgba = color


def mk_label(text="", size=13, bold=False, color=TEXT, **kw):
    return Label(text=text, font_name=FONT_NAME, font_size=sp(size),
                 bold=bold, color=color, **kw)


class RoundButton(Button):
    """圆角按钮, 背景由 canvas 绘制(便于任意圆角/颜色)"""
    def __init__(self, text="", size=15, bold=True, color=(1, 1, 1, 1),
                 bg=PRIMARY, radius=dp(14), **kw):
        kw.setdefault("background_normal", "")
        kw.setdefault("background_color", (0, 0, 0, 0))
        super().__init__(text=text, font_name=FONT_NAME, font_size=sp(size),
                         bold=bold, color=color, **kw)
        paint_bg(self, bg, radius)

    def set_bg(self, color):
        set_bg_color(self, color)


# ---------- 数据存储 ----------
def data_dir():
    app = App.get_running_app()
    d = getattr(app, "user_data_dir", None) if app else None
    d = d or BASE_DIR
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except OSError:
        return BASE_DIR


def data_path():
    return os.path.join(data_dir(), "checkin_data.json")


def load_data():
    p = data_path()
    empty = {"records": {}, "notify_enabled": True}
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("records", {})
                data.setdefault("notify_enabled", True)
                data["records"] = _normalize_records(data["records"])
                return data
        except (json.JSONDecodeError, OSError, ValueError):
            pass
    return empty


def _normalize_records(records):
    """兼容旧格式: 老版本记录是 "HH:MM:SS" 字符串, 新格式是 dict"""
    out = {}
    if not isinstance(records, dict):
        return out
    for k, v in records.items():
        if isinstance(v, dict):
            out[k] = {"time": str(v.get("time", "")), "makeup": bool(v.get("makeup"))}
        else:
            out[k] = {"time": str(v), "makeup": False}
    return out



def save_data(data):
    """先写临时文件再替换, 避免写一半损坏数据"""
    p = data_path()
    try:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
    except OSError:
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


# ---------- 日期格 ----------
class DayCell(BoxLayout):
    """日期格: 已打卡=绿底白字, 补打卡=浅绿底深绿字, 今天=白底蓝框, 其余=浅灰底"""

    def __init__(self, day=None, state="normal", weekend=False,
                 date_str=None, on_tap=None, **kw):
        super().__init__(padding=0, **kw)
        self.date_str = date_str
        self.on_tap = on_tap
        if day is None:
            paint_bg(self, (0, 0, 0, 0), dp(10))
            return
        if state == "done":
            paint_bg(self, DONE_BG, dp(10))
            color = (1, 1, 1, 1)
        elif state == "makeup":
            paint_bg(self, PRIMARY_L, dp(10))
            color = PRIMARY_D
        elif state == "today":
            paint_bg(self, (1, 1, 1, 1), dp(10), border=BLUE, border_w=dp(1.5))
            color = BLUE
        else:
            paint_bg(self, CELL_BG, dp(10))
            color = RED if weekend else TEXT
        self.add_widget(Label(text=str(day), font_name=FONT_NAME, font_size=sp(13),
                              bold=(state != "normal"), color=color))

    def on_touch_down(self, touch):
        if self.date_str and self.on_tap and self.collide_point(*touch.pos):
            self.on_tap(self.date_str)
            return True
        return super().on_touch_down(touch)


# ---------- 弹窗 ----------
class InfoPopup(ModalView):
    """白卡片弹窗 (安卓上比默认弹窗好看很多)"""

    def __init__(self, title, msg, button_text="好的", cancel_text=None,
                 on_confirm=None, **kw):
        super().__init__(size_hint=(1, 1), auto_dismiss=True,
                         background_color=(0, 0, 0, 0.45), **kw)

        card = BoxLayout(orientation="vertical", size_hint=(0.86, None), height=dp(196),
                         pos_hint={"center_x": 0.5, "center_y": 0.5},
                         padding=(dp(20), dp(18)), spacing=dp(8))
        paint_bg(card, CARD, dp(18))
        card.add_widget(mk_label(title, 17, True, TEXT, size_hint_y=None, height=dp(28)))
        card.add_widget(mk_label(msg, 13, False, SUB, halign="center", valign="middle"))

        if cancel_text:
            row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(46))
            cancel = RoundButton(cancel_text, 15, True, TEXT, GREY_BG, dp(24))
            cancel.bind(on_release=lambda *_: self.dismiss())
            ok = RoundButton(button_text, 15, True, (1, 1, 1, 1), PRIMARY, dp(24))
            ok.bind(on_release=lambda *_: self._confirm(on_confirm))
            row.add_widget(cancel)
            row.add_widget(ok)
            card.add_widget(row)
        else:
            btn = RoundButton(button_text, 15, True, (1, 1, 1, 1), PRIMARY, dp(24),
                              size_hint_y=None, height=dp(46))
            btn.bind(on_release=lambda *_: self._confirm(on_confirm))
            card.add_widget(btn)
        self.add_widget(card)

    def _confirm(self, on_confirm):
        self.dismiss()
        if on_confirm:
            Clock.schedule_once(lambda *_: on_confirm(), 0.25)


class CalendarGrid(GridLayout):
    """月历网格, 由 App 动态填充"""
    def __init__(self, **kw):
        kw.setdefault("cols", 7)
        super().__init__(**kw)


class CheckInKivyApp(App):
    title = "每日打卡"

    # ================= 构建界面 =================
    def build(self):
        self._today = datetime.date.today()
        self.view_year = self._today.year
        self.view_month = self._today.month
        self.data = load_data()
        self.last_remind = None

        if platform == "android":
            self._request_notification_permission()

        root = BoxLayout(orientation="vertical", padding=(dp(14), dp(10), dp(14), dp(10)),
                         spacing=dp(8))
        paint_bg(root, BG, dp(0))

        # --- 标题行 ---
        head = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(6))
        head.add_widget(mk_label("每日打卡", 19, True, TEXT))
        self.sub_label = mk_label("", 11, False, SUB, halign="right", valign="middle")
        head.add_widget(self.sub_label)
        root.add_widget(head)

        # --- 月份导航 ---
        nav = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        btn_prev = RoundButton("<", 17, True, TEXT, CARD, dp(14),
                               size_hint_x=None, width=dp(38))
        btn_next = RoundButton(">", 17, True, TEXT, CARD, dp(14),
                               size_hint_x=None, width=dp(38))
        btn_prev.bind(on_release=lambda *_: self.change_month(-1))
        btn_next.bind(on_release=lambda *_: self.change_month(1))
        self.month_label = mk_label("", 18, True, TEXT)
        nav.add_widget(btn_prev)
        nav.add_widget(self.month_label)
        nav.add_widget(btn_next)
        root.add_widget(nav)

        # --- 星期表头 ---
        week = GridLayout(cols=7, size_hint_y=None, height=dp(24))
        for i, w in enumerate(["一", "二", "三", "四", "五", "六", "日"]):
            week.add_widget(mk_label(w, 11, True, RED if i >= 5 else SUB))
        root.add_widget(week)

        # --- 日历卡片(自适应剩余高度) ---
        cal_card = BoxLayout(padding=dp(6), size_hint_y=1)
        paint_bg(cal_card, CARD, dp(16))
        self.cal = CalendarGrid(spacing=dp(3))
        cal_card.add_widget(self.cal)
        root.add_widget(cal_card)

        # --- 统计卡片 ---
        stats = BoxLayout(size_hint_y=None, height=dp(58), padding=(dp(8), dp(6)),
                          spacing=dp(4))
        paint_bg(stats, CARD, dp(16))
        self.stat_streak = self._stat_block(stats, "连续打卡", "0", "天")
        self.stat_total = self._stat_block(stats, "累计打卡", "0", "天")
        self.stat_month = self._stat_block(stats, "本月打卡", "0", "天")
        root.add_widget(stats)

        # --- 打卡按钮 ---
        self.btn = RoundButton("今日打卡", 17, True, (1, 1, 1, 1), PRIMARY, dp(16),
                               size_hint_y=None, height=dp(54))
        self.btn.bind(on_release=self.do_check_in)
        root.add_widget(self.btn)

        # --- 底部: 提醒开关 + 状态 ---
        bottom = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
        self.notify_btn = RoundButton("", 11, True, (1, 1, 1, 1), BLUE, dp(15),
                                      size_hint_x=None, width=dp(104))
        self.notify_btn.bind(on_release=self.toggle_notify)
        bottom.add_widget(self.notify_btn)
        self.status_label = mk_label("", 11, False, SUB, halign="right")
        bottom.add_widget(self.status_label)
        root.add_widget(bottom)

        # 渲染 + 状态
        self.refresh()
        Clock.schedule_once(lambda *_: self.check_reminder(), 2)
        Clock.schedule_interval(lambda *_: self.check_reminder(), 30)
        return root

    @staticmethod
    def _stat_block(parent, caption, value, unit):
        box = BoxLayout(orientation="vertical", spacing=dp(1))
        num = mk_label(value, 18, True, TEXT, halign="center", valign="middle")
        box.add_widget(num)
        box.add_widget(mk_label(caption, 10, False, SUB, halign="center", valign="middle"))
        parent.add_widget(box)
        return num

    # ---------- 通知权限 ----------
    def _request_notification_permission(self):
        try:
            from android.permissions import request_permissions, check_permission
            if not check_permission("android.permission.POST_NOTIFICATIONS"):
                request_permissions(["android.permission.POST_NOTIFICATIONS"])
        except Exception:
            pass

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
        today = datetime.date.today()
        self.month_label.text = self._month_text()
        self.sub_label.text = f"今天 {today.month}月{today.day}日"

        g = self.cal
        g.clear_widgets()

        first_weekday = calendar.weekday(self.view_year, self.view_month, 1)  # 周一=0
        days_in_month = calendar.monthrange(self.view_year, self.view_month)[1]
        today_str = today.strftime("%Y-%m-%d")
        records = self.data.get("records", {})

        for _ in range(first_weekday):
            g.add_widget(DayCell(None))

        for day in range(1, days_in_month + 1):
            date_str = f"{self.view_year:04d}-{self.view_month:02d}-{day:02d}"
            weekend = calendar.weekday(self.view_year, self.view_month, day) >= 5
            rec = records.get(date_str)
            if rec is not None:
                state = "makeup" if rec.get("makeup") else "done"
            elif date_str == today_str:
                state = "today"
            else:
                state = "normal"
            g.add_widget(DayCell(day, state, weekend, date_str=date_str,
                                 on_tap=self.on_day_tap))

        # 补齐整行, 保持格子等宽
        total = first_weekday + days_in_month
        rows = max(int(math.ceil(total / 7.0)), 5)
        for _ in range(rows * 7 - total):
            g.add_widget(DayCell(None))

        self._update_streak()
        self._update_today_status()

    def _update_today_status(self):
        date_str = datetime.date.today().strftime("%Y-%m-%d")
        records = self.data.get("records", {})
        if date_str in records:
            self.btn.text = "今日已打卡 √"
            self.btn.set_bg(GREY_BG)
            self.btn.color = (0.35, 0.40, 0.47, 1)
            self.status_label.text = f"打卡时间 {self._rec_time(records[date_str])}"
        else:
            self.btn.text = "今日打卡"
            self.btn.set_bg(PRIMARY)
            self.btn.color = (1, 1, 1, 1)
            self.status_label.text = "点过去的日期可以补打卡"
        self._update_notify_btn()

    @staticmethod
    def _rec_time(rec):
        t = rec.get("time", "") if isinstance(rec, dict) else str(rec)
        return t[:5] if len(t) >= 5 else t

    def _update_streak(self):
        records = self.data.get("records", {})
        streak, d = 0, datetime.date.today()
        if d.strftime("%Y-%m-%d") not in records:
            d -= datetime.timedelta(days=1)
        while d.strftime("%Y-%m-%d") in records:
            streak += 1
            d -= datetime.timedelta(days=1)

        prefix = f"{self.view_year:04d}-{self.view_month:02d}-"
        month_count = sum(1 for k in records if k.startswith(prefix))

        self.stat_streak.text = str(streak)
        self.stat_total.text = str(len(records))
        self.stat_month.text = str(month_count)

    def _update_notify_btn(self):
        if self.data.get("notify_enabled", True):
            self.notify_btn.text = "提醒已开启"
            self.notify_btn.set_bg(BLUE)
            self.notify_btn.color = (1, 1, 1, 1)
        else:
            self.notify_btn.text = "提醒已关闭"
            self.notify_btn.set_bg(GREY_BG)
            self.notify_btn.color = (0.35, 0.40, 0.47, 1)

    # ---------- 打卡 ----------
    def do_check_in(self, *_):
        date_str = datetime.date.today().strftime("%Y-%m-%d")
        if date_str in self.data.get("records", {}):
            self.show_popup("今天已打卡", "今天已经打过卡啦, 明天再来~")
            return
        now = datetime.datetime.now()
        self.data.setdefault("records", {})[date_str] = {
            "time": now.strftime("%H:%M:%S"), "makeup": False}
        try:
            save_data(self.data)
        except OSError as e:
            self.show_popup("保存失败", f"数据写入失败:\n{e}")
            return
        self._today = now.date()
        self.view_year, self.view_month = self._today.year, self._today.month
        self.refresh()
        self.show_popup("打卡成功", f"今日 {now.strftime('%H:%M')} 打卡成功, 继续保持!")

    # ---------- 补打卡(点日历上的日期) ----------
    def on_day_tap(self, date_str):
        try:
            d = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            return
        today = datetime.date.today()
        rec = self.data.get("records", {}).get(date_str)

        if rec is not None:
            tag = "补打卡" if rec.get("makeup") else "打卡"
            self.show_popup(f"{d.month}月{d.day}日",
                            f"这天已{tag}, 时间 {self._rec_time(rec)}")
            return

        if d > today:
            self.show_popup("还不能打卡", f"{d.month}月{d.day}日 还没到呢~")
            return

        if d == today:
            self.do_check_in()
            return

        self.show_popup(f"补打卡 {d.month}月{d.day}日",
                        "这一天还没有打卡记录, 要补上吗?",
                        "确定补打卡", cancel_text="取消",
                        on_confirm=lambda: self._do_makeup(date_str, d))

    def _do_makeup(self, date_str, d):
        now = datetime.datetime.now()
        self.data.setdefault("records", {})[date_str] = {
            "time": now.strftime("%H:%M:%S"), "makeup": True}
        try:
            save_data(self.data)
        except OSError as e:
            self.show_popup("保存失败", f"数据写入失败:\n{e}")
            return
        self.refresh()
        self.show_popup("补打卡成功",
                        f"{d.month}月{d.day}日 已记为补打卡, 连续天数已更新")

    # ---------- 提醒开关 ----------
    def toggle_notify(self, *_):
        self.data["notify_enabled"] = not self.data.get("notify_enabled", True)
        try:
            save_data(self.data)
        except OSError:
            pass
        self._update_notify_btn()
        if self.data["notify_enabled"]:
            self.status_label.text = "每天 12 点后未打卡会提醒"
        else:
            self.status_label.text = "已关闭打卡提醒"

    # ---------- 12 点未打卡提醒 ----------
    def check_reminder(self, *_):
        now = datetime.datetime.now()
        today = now.date()

        # 跨天: 自动切回当月并刷新
        if today != self._today:
            self._today = today
            self.last_remind = None
            self.view_year, self.view_month = today.year, today.month
            self.refresh()

        if not self.data.get("notify_enabled", True):
            return
        date_str = today.strftime("%Y-%m-%d")
        if now.hour < 12 or date_str in self.data.get("records", {}):
            return
        if self.last_remind is not None and \
                (now - self.last_remind).total_seconds() < 15 * 60:
            return
        self.last_remind = now
        self._fire_reminder()

    def _fire_reminder(self):
        """安卓上发系统通知; 桌面预览时用弹窗"""
        msg = "今天中午已过, 你还没有打卡哦! 别忘了完成任务~"
        if platform != "android":
            self.show_popup("打卡提醒", msg)
            return
        try:
            from plyer import notification
            notification.notify(
                title="打卡提醒",
                message=msg,
                app_name="每日打卡",
                app_icon=os.path.join(BASE_DIR, "icon.png"),
                timeout=10,
            )
        except Exception:
            self.show_popup("打卡提醒", msg)

    # ---------- 弹窗 ----------
    def show_popup(self, title, msg, button_text="好的", cancel_text=None, on_confirm=None):
        InfoPopup(title, msg, button_text, cancel_text=cancel_text,
                  on_confirm=on_confirm).open()


if __name__ == "__main__":
    CheckInKivyApp().run()
