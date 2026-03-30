#!/usr/bin/env python3

from __future__ import annotations

import csv
import ctypes
from ctypes import util as ctypes_util
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox


DATA_FILE = Path("payment_log.csv")
HOUR_START = 8
HOUR_END = 19
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

BACKGROUND_COLOR = "#eef3ff"
PANEL_FILL = "#f8fbff"
TEXT_COLOR = "#0D0C1D"
BUTTON_FILL = "#f7faff"
BUTTON_HOVER_FILL = "#fcfdff"
BUTTON_PRESS_FILL = "#edf3ff"
BUTTON_TEXT = "#0D0C1D"
CHIP_FILL = "#E5F1E5"
CHIP_TEXT = "#0D0C1D"
TRANSPARENT_COLOR = "systemTransparent"
NS_WINDOW_STYLE_MASK_FULL_SIZE_CONTENT_VIEW = 1 << 15
NS_VISUAL_EFFECT_MATERIAL_TITLEBAR = 3
NS_WINDOW_TITLE_HIDDEN = 1


@dataclass(slots=True)
class PaymentRecord:
    timestamp: datetime

    @property
    def weekday_name(self) -> str:
        return self.timestamp.strftime("%A")

    @property
    def hour(self) -> int:
        return self.timestamp.hour


@dataclass(slots=True)
class GlassButton:
    key: str
    label: str
    command: Callable[[], None]

def ensure_data_file() -> None:
    if DATA_FILE.exists():
        return

    with DATA_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["timestamp"])


def save_payment(timestamp: datetime) -> None:
    ensure_data_file()
    with DATA_FILE.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow([timestamp.isoformat()])


def load_payments() -> list[PaymentRecord]:
    ensure_data_file()
    records: list[PaymentRecord] = []

    with DATA_FILE.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            timestamp_text = (row.get("timestamp") or "").strip()
            if not timestamp_text:
                continue

            try:
                timestamp = datetime.fromisoformat(timestamp_text)
            except ValueError:
                continue

            records.append(PaymentRecord(timestamp=timestamp))

    return records


def clear_payments() -> None:
    with DATA_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["timestamp"])


def write_payments(records: list[PaymentRecord]) -> None:
    with DATA_FILE.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["timestamp"])
        for record in records:
            writer.writerow([record.timestamp.isoformat()])


def count_by_hour(records: list[PaymentRecord]) -> list[int]:
    hourly_counts = Counter(
        record.hour for record in records if HOUR_START <= record.hour <= HOUR_END
    )
    return [hourly_counts.get(hour, 0) for hour in range(HOUR_START, HOUR_END + 1)]


def count_by_weekday(records: list[PaymentRecord]) -> list[int]:
    weekday_counts = Counter(
        record.weekday_name for record in records if record.weekday_name in WEEKDAYS
    )
    return [weekday_counts.get(day, 0) for day in WEEKDAYS]


def format_hour(hour: int) -> str:
    suffix = "AM" if hour < 12 else "PM"
    display_hour = hour if 1 <= hour <= 12 else abs(hour - 12)
    if display_hour == 0:
        display_hour = 12
    return f"{display_hour}:00 {suffix}"


class _NSPoint(ctypes.Structure):
    _fields_ = [("x", ctypes.c_double), ("y", ctypes.c_double)]


class _NSSize(ctypes.Structure):
    _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]


class _NSRect(ctypes.Structure):
    _fields_ = [("origin", _NSPoint), ("size", _NSSize)]


class MacWindowBlur:
    def __init__(self) -> None:
        self.available = False
        self.effect_view: int | None = None
        self._class_cache: dict[str, int] = {}
        self._selector_cache: dict[str, int] = {}

        if sys.platform != "darwin":
            return

        objc_path = ctypes_util.find_library("objc")
        appkit_path = ctypes_util.find_library("AppKit")
        if not objc_path or not appkit_path:
            return

        self._objc = ctypes.CDLL(objc_path)
        ctypes.CDLL(appkit_path)

        self._objc.objc_getClass.restype = ctypes.c_void_p
        self._objc.objc_getClass.argtypes = [ctypes.c_char_p]
        self._objc.sel_registerName.restype = ctypes.c_void_p
        self._objc.sel_registerName.argtypes = [ctypes.c_char_p]

        self._send_ptr = ctypes.CFUNCTYPE(
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
        )(("objc_msgSend", self._objc))
        self._send_ulong = ctypes.CFUNCTYPE(
            ctypes.c_ulong,
            ctypes.c_void_p,
            ctypes.c_void_p,
        )(("objc_msgSend", self._objc))
        self._send_rect = ctypes.CFUNCTYPE(
            _NSRect,
            ctypes.c_void_p,
            ctypes.c_void_p,
        )(("objc_msgSend", self._objc))
        self._send_ptr_rect = ctypes.CFUNCTYPE(
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            _NSRect,
        )(("objc_msgSend", self._objc))
        self._send_void_ptr = ctypes.CFUNCTYPE(
            None,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
        )(("objc_msgSend", self._objc))
        self._send_void_bool = ctypes.CFUNCTYPE(
            None,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_bool,
        )(("objc_msgSend", self._objc))
        self._send_void_ulong = ctypes.CFUNCTYPE(
            None,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_ulong,
        )(("objc_msgSend", self._objc))
        self._send_void_rect = ctypes.CFUNCTYPE(
            None,
            ctypes.c_void_p,
            ctypes.c_void_p,
            _NSRect,
        )(("objc_msgSend", self._objc))
        self._send_ptr_ulong = ctypes.CFUNCTYPE(
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_ulong,
        )(("objc_msgSend", self._objc))

        self.available = True

    def install(self) -> bool:
        if not self.available:
            return False
        if self.effect_view is not None:
            return True

        window = self._main_window()
        if not window:
            return False

        style_mask = self._send_ulong(window, self._selector("styleMask"))
        self._send_void_ulong(
            window,
            self._selector("setStyleMask:"),
            style_mask | NS_WINDOW_STYLE_MASK_FULL_SIZE_CONTENT_VIEW,
        )
        self._send_void_bool(
            window,
            self._selector("setTitlebarAppearsTransparent:"),
            True,
        )
        self._send_void_ulong(
            window,
            self._selector("setTitleVisibility:"),
            NS_WINDOW_TITLE_HIDDEN,
        )
        self._send_void_bool(
            window,
            self._selector("setMovableByWindowBackground:"),
            True,
        )

        content_view = self._send_ptr(window, self._selector("contentView"))
        if not content_view:
            return False
        self._send_ptr(content_view, self._selector("retain"))

        bounds = self._send_rect(content_view, self._selector("bounds"))
        effect_alloc = self._send_ptr(
            self._objc_class("NSVisualEffectView"),
            self._selector("alloc"),
        )
        effect_view = self._send_ptr_rect(
            effect_alloc,
            self._selector("initWithFrame:"),
            bounds,
        )
        if not effect_view:
            return False

        clear_color = self._send_ptr(
            self._objc_class("NSColor"),
            self._selector("clearColor"),
        )

        # 18 = width sizable + height sizable.
        self._send_void_ulong(effect_view, self._selector("setAutoresizingMask:"), 18)
        # 0 = behind-window blending, 3 = titlebar material, 1 = active.
        self._send_void_ulong(effect_view, self._selector("setBlendingMode:"), 0)
        self._send_void_ulong(
            effect_view,
            self._selector("setMaterial:"),
            NS_VISUAL_EFFECT_MATERIAL_TITLEBAR,
        )
        self._send_void_ulong(effect_view, self._selector("setState:"), 1)

        self._send_void_bool(window, self._selector("setOpaque:"), False)
        self._send_void_ptr(window, self._selector("setBackgroundColor:"), clear_color)
        self._send_void_ptr(window, self._selector("setContentView:"), effect_view)
        self._send_void_ptr(effect_view, self._selector("addSubview:"), content_view)
        self._send_void_rect(content_view, self._selector("setFrame:"), bounds)
        self._send_void_ulong(content_view, self._selector("setAutoresizingMask:"), 18)

        self.effect_view = int(effect_view)
        return True

    def _main_window(self) -> int:
        app = self._send_ptr(
            self._objc_class("NSApplication"),
            self._selector("sharedApplication"),
        )
        if not app:
            return 0

        window = self._send_ptr(app, self._selector("mainWindow"))
        if not window:
            window = self._send_ptr(app, self._selector("keyWindow"))
        if not window:
            windows = self._send_ptr(app, self._selector("windows"))
            if windows:
                count = self._send_ulong(windows, self._selector("count"))
                if count:
                    window = self._send_ptr_ulong(
                        windows,
                        self._selector("objectAtIndex:"),
                        0,
                    )
        return int(window or 0)

    def _objc_class(self, name: str) -> int:
        cached = self._class_cache.get(name)
        if cached is not None:
            return cached
        class_pointer = int(self._objc.objc_getClass(name.encode("utf-8")) or 0)
        self._class_cache[name] = class_pointer
        return class_pointer

    def _selector(self, name: str) -> int:
        cached = self._selector_cache.get(name)
        if cached is not None:
            return cached
        selector = int(self._objc.sel_registerName(name.encode("utf-8")) or 0)
        self._selector_cache[name] = selector
        return selector


class CollectionTrackerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Collection Tracker")
        self.root.geometry("456x336")
        self.root.minsize(456, 336)
        self.root.configure(bg=BACKGROUND_COLOR)
        self.mac_blur = MacWindowBlur()
        self.blur_installed = False
        self.transparent_surface = False
        self.blur_attempts = 0

        ensure_data_file()
        self.records = load_payments()

        self.total_text = "0"
        self.button_states: dict[str, str] = {}

        self.canvas = tk.Canvas(
            self.root,
            bg=BACKGROUND_COLOR,
            highlightthickness=0,
            borderwidth=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.buttons = [
            GlassButton("add ➕", "Add ➕", self.register_payment),
            GlassButton("charts 📊", "Charts 📊", self.show_charts),
            GlassButton("clear 🗑️", "Clear 🗑️", self.clear_data),
        ]
        self.button_commands = {button.key: button.command for button in self.buttons}
        for button in self.buttons:
            self.button_states[button.key] = "normal"

        self._refresh_summary()

        self.canvas.bind("<Configure>", self._handle_resize)
        self.root.bind("<Return>", self._handle_enter_key)
        self.root.bind("<space>", self._handle_space_key)
        self.root.bind("<BackSpace>", self._handle_backspace_key)
        self.root.protocol("WM_DELETE_WINDOW", self._handle_close)

        self._apply_window_effects()
        self._draw_scene()

    def _apply_window_effects(self) -> None:
        if sys.platform != "darwin" or not self.mac_blur.available:
            return
        self.root.after(0, self._install_native_blur)

    def _install_native_blur(self) -> None:
        if self.blur_installed:
            return

        try:
            self.root.update_idletasks()
            installed = self.mac_blur.install()
        except Exception:
            installed = False

        if installed:
            self.blur_installed = True
            self.transparent_surface = self._enable_transparent_surface()
            if not self.transparent_surface:
                self._enable_alpha_fallback()
            self._draw_scene()
            return

        self.blur_attempts += 1
        if self.blur_attempts < 20:
            self.root.after(120, self._install_native_blur)

    def _enable_transparent_surface(self) -> bool:
        try:
            self.root.attributes("-transparent", True)
        except tk.TclError:
            pass

        try:
            self.root.configure(bg=TRANSPARENT_COLOR)
            self.canvas.configure(bg=TRANSPARENT_COLOR)
        except tk.TclError:
            self.root.configure(bg=BACKGROUND_COLOR)
            self.canvas.configure(bg=BACKGROUND_COLOR)
            return False
        return True

    def _enable_alpha_fallback(self) -> None:
        try:
            self.root.wm_attributes("-alpha", 0.92)
        except tk.TclError:
            return

    def _handle_resize(self, event: tk.Event) -> None:
        if event.widget is self.canvas:
            self._draw_scene()

    def _configure_button_bindings(self, tag: str, key: str) -> None:
        self.canvas.tag_bind(tag, "<Enter>", lambda _event: self._set_button_state(key, "hover"))
        self.canvas.tag_bind(tag, "<Leave>", lambda _event: self._set_button_state(key, "normal"))
        self.canvas.tag_bind(tag, "<Button-1>", lambda _event: self._press_button(key))

    def _set_button_state(self, key: str, state: str) -> None:
        if self.button_states.get(key) == state:
            return
        self.button_states[key] = state
        self._draw_scene()

    def _press_button(self, key: str) -> None:
        self.button_states[key] = "pressed"
        self._draw_scene()
        self.root.after(90, lambda: self._invoke_button(key))

    def _invoke_button(self, key: str) -> None:
        self.button_states[key] = "hover"
        self._draw_scene()
        command = self.button_commands.get(key)
        if command is not None:
            command()

    def _draw_scene(self) -> None:
        width = max(self.canvas.winfo_width(), self.root.winfo_width(), 456)
        height = max(self.canvas.winfo_height(), self.root.winfo_height(), 336)

        self.canvas.delete("all")
        if not self.transparent_surface:
            self.canvas.create_rectangle(0, 0, width, height, fill=PANEL_FILL, outline="")

        inset = 0 if self.transparent_surface else 10
        left = inset
        right = width - inset
        top = inset
        bottom = height - inset
        radius = min(42, int(min(right - left, bottom - top) * 0.08))

        self._create_rounded_rect(
            left,
            top,
            right,
            bottom,
            radius,
            fill="" if self.transparent_surface else PANEL_FILL,
            outline="",
        )

        center_x = width / 2
        panel_width = right - left
        panel_height = bottom - top
        title_y = top + panel_height * 0.25
        buttons_y = top + panel_height * 0.43
        stats_title_y = top + panel_height * 0.66
        total_chip_y = top + panel_height * 0.80
        title_font_size = max(20, min(31, int(panel_width * 0.05)))
        stats_font_size = max(17, min(29, int(panel_width * 0.045)))
        total_chip_width = max(84, int(panel_width * 0.16))
        total_chip_height = max(42, int(min(total_chip_width * 0.49, panel_height * 0.12)))
        self.canvas.create_text(
            center_x,
            title_y,
            text="Collection Tracker",
            fill=TEXT_COLOR,
            font=("Avenir Next", title_font_size, "normal"),
        )

        self._draw_button_row(center_x, buttons_y, panel_width, panel_height)

        self.canvas.create_text(
            center_x,
            stats_title_y,
            text="Total Payments",
            fill=TEXT_COLOR,
            font=("Avenir Next", stats_font_size, "normal"),
        )
        self._draw_stat_chip(
            center_x,
            total_chip_y,
            total_chip_width,
            total_chip_height,
            self.total_text,
            large=True,
        )

    def _draw_button_row(
        self,
        center_x: float,
        center_y: float,
        panel_width: float,
        panel_height: float,
    ) -> None:
        button_width = max(90, int(panel_width * 0.18))
        button_height = max(40, int(min(button_width * 0.48, panel_height * 0.14)))
        gap = max(12, int(panel_width * 0.03))
        total_width = (button_width * len(self.buttons)) + (gap * (len(self.buttons) - 1))
        start_x = center_x - (total_width / 2) + (button_width / 2)

        for index, button in enumerate(self.buttons):
            x = start_x + index * (button_width + gap)
            self._draw_button(button, x, center_y, button_width, button_height)

    def _draw_button(
        self,
        button: GlassButton,
        center_x: float,
        center_y: float,
        width: float,
        height: float,
    ) -> None:
        state = self.button_states.get(button.key, "normal")
        fill = BUTTON_FILL
        if state == "hover":
            fill = BUTTON_HOVER_FILL
        elif state == "pressed":
            fill = BUTTON_PRESS_FILL

        x1 = center_x - (width / 2)
        y1 = center_y - (height / 2)
        x2 = center_x + (width / 2)
        y2 = center_y + (height / 2)
        radius = height / 2
        tag = f"button-{button.key}"
        font_size = max(13, min(20, int(width * 0.12)))

        self._create_rounded_rect(
            x1,
            y1,
            x2,
            y2,
            radius,
            fill=fill,
            outline="",
            tags=(tag,),
        )
        self.canvas.create_text(
            center_x,
            center_y,
            text=button.label,
            fill=BUTTON_TEXT,
            font=("Avenir Next", font_size, "normal"),
            tags=(tag,),
        )
        self._configure_button_bindings(tag, button.key)

    def _draw_stat_chip(
        self,
        center_x: float,
        center_y: float,
        width: float,
        height: float,
        value: str,
        *,
        large: bool = False,
    ) -> None:
        x1 = center_x - (width / 2)
        y1 = center_y - (height / 2)
        x2 = center_x + (width / 2)
        y2 = center_y + (height / 2)
        radius = height / 2
        font_size = max(16, min(30 if large else 20, int(height * 0.42)))

        self._create_rounded_rect(
            x1,
            y1,
            x2,
            y2,
            radius,
            fill=CHIP_FILL,
            outline="",
        )
        self.canvas.create_text(
            center_x,
            center_y,
            text=value,
            fill=CHIP_TEXT,
            font=("Avenir Next", font_size, "normal"),
        )

    def _create_rounded_rect(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        radius: float,
        **kwargs: object,
    ) -> int:
        radius = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
        points = [
            x1 + radius,
            y1,
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        return self.canvas.create_polygon(
            points,
            smooth=True,
            splinesteps=36,
            **kwargs,
        )

    def _refresh_summary(self) -> None:
        self.total_text = str(len(self.records))
        self._draw_scene()

    def _handle_enter_key(self, event: tk.Event) -> str:
        self.register_payment()
        return "break"

    def _handle_space_key(self, event: tk.Event) -> str:
        self.register_payment()
        return "break"

    def _handle_backspace_key(self, event: tk.Event) -> str:
        self.undo_latest_payment()
        return "break"

    def register_payment(self) -> None:
        timestamp = datetime.now()
        save_payment(timestamp)
        self.records.append(PaymentRecord(timestamp=timestamp))
        self._refresh_summary()

    def undo_latest_payment(self) -> None:
        self.records = load_payments()
        if not self.records:
            return

        self.records.pop()
        write_payments(self.records)
        self._refresh_summary()

    def clear_data(self) -> None:
        should_clear = messagebox.askyesno(
            "Clear all data",
            "This will delete all saved payments.\n\nDo you want to continue?",
        )
        if not should_clear:
            return

        clear_payments()
        self.records = []
        self._refresh_summary()

    def show_charts(self) -> None:
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            messagebox.showerror(
                "Missing dependency",
                "matplotlib is not installed.\n\nRun:\npython3 -m pip install -r requirements.txt",
            )
            return

        self.records = load_payments()
        if not self.records:
            messagebox.showinfo("No data", "No payments have been registered yet.")
            return

        hours = list(range(HOUR_START, HOUR_END + 1))
        hour_counts = count_by_hour(self.records)
        weekday_counts = count_by_weekday(self.records)

        fig, axes = plt.subplots(2, 1, figsize=(11, 9))
        fig.suptitle("Collection Efficiency", fontsize=16, fontweight="bold")

        axes[0].bar(hours, hour_counts, color="#7b8b94")
        axes[0].set_title("Most Efficient Hours (8 AM - 7 PM)")
        axes[0].set_xlabel("Hour")
        axes[0].set_ylabel("Payments")
        axes[0].set_xticks(hours)
        axes[0].set_xticklabels(
            [format_hour(hour) for hour in hours],
            rotation=45,
            ha="right",
        )

        weekday_positions = list(range(len(WEEKDAYS)))
        axes[1].bar(weekday_positions, weekday_counts, color="#9ba7ad")
        axes[1].set_title("Most Efficient Days (Monday - Saturday)")
        axes[1].set_xlabel("Day")
        axes[1].set_ylabel("Payments")
        axes[1].set_xticks(weekday_positions)
        axes[1].set_xticklabels(WEEKDAYS)
        axes[1].set_xlim(-0.5, len(WEEKDAYS) - 0.5)

        plt.tight_layout()
        plt.show()

    def _handle_close(self) -> None:
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    CollectionTrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
