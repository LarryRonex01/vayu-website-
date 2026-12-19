import json
import os
import time
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex

# Theme Palette (Dark Blue + Green + High-Contrast Accents)
BG_DARK_BLUE = get_color_from_hex("#071124")
CARD_BLUE = get_color_from_hex("#0E203F")
BORDER_BLUE = get_color_from_hex("#1D3B6E")
GREEN_ACCENT = get_color_from_hex("#22C55E")
RED_ESTOP = get_color_from_hex("#DC2626")
TEXT_WHITE = get_color_from_hex("#F8FAFC")
TEXT_MUTED = get_color_from_hex("#94A3B8")
AMBER_WARN = get_color_from_hex("#F59E0B")

ROBOT_AEGIS_KEYS = {
    "VAYU-RBT-001": "JB38N-AEGIS-BH85N-QBJPN-CG825",
    "VAYU-RBT-002": "KX92L-AEGIS-MT41P-RWNQD-ZL710",
    "VAYU-RBT-003": "PM47V-AEGIS-YT63K-HBCMF-NQ508",
}
VALID_OTP = "123456"
MAX_FAILED_ATTEMPTS = 3
LOCK_DURATION_SECONDS = 5 * 60  # 5 minutes


def set_bg_color(widget, rgba):
    with widget.canvas.before:
        Color(*rgba)
        rect = Rectangle(pos=widget.pos, size=widget.size)

    def _update(instance, value):
        rect.pos = instance.pos
        rect.size = instance.size

    widget.bind(pos=_update, size=_update)


class StyledButton(Button):
    def __init__(self, bg_color=GREEN_ACCENT, text_color=BG_DARK_BLUE, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = bg_color
        self.color = text_color
        self.bold = True
        self.font_size = dp(15)
        self.size_hint_y = None
        self.height = dp(50)


class KeyScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.failed_attempts = 0
        self.lock_until = 0.0
        self.lock_event = None
        self.state_file = self._get_state_path()

        root = BoxLayout(
            orientation="vertical",
            padding=dp(22),
            spacing=dp(16),
        )
        set_bg_color(root, BG_DARK_BLUE)

        root.add_widget(BoxLayout(size_hint_y=0.08))

        header_box = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(6),
            size_hint_y=None,
            height=dp(120),
        )
        set_bg_color(header_box, CARD_BLUE)

        title_lbl = Label(
            text="VAYU 1.0 - AMR WAREHOUSE",
            font_size=dp(21),
            bold=True,
            color=GREEN_ACCENT,
            halign="center",
            valign="middle",
        )
        title_lbl.bind(size=title_lbl.setter("text_size"))

        sub_lbl = Label(
            text="By NEXL C-CORP",
            font_size=dp(14),
            bold=True,
            color=TEXT_WHITE,
            halign="center",
            valign="middle",
        )
        sub_lbl.bind(size=sub_lbl.setter("text_size"))

        header_box.add_widget(title_lbl)
        header_box.add_widget(sub_lbl)
        root.add_widget(header_box)

        form_box = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(12),
            size_hint_y=None,
            height=dp(285),
        )
        set_bg_color(form_box, CARD_BLUE)

        prompt_lbl = Label(
            text="Robot Binding & Key Verification",
            font_size=dp(14),
            bold=True,
            color=TEXT_MUTED,
            size_hint_y=None,
            height=dp(24),
            halign="left",
        )
        prompt_lbl.bind(size=prompt_lbl.setter("text_size"))

        self.serial_input = TextInput(
            hint_text="Robot Serial Number (Ex: VAYU-RBT-001)",
            multiline=False,
            font_size=dp(15),
            padding=[dp(14), dp(14)],
            background_color=BG_DARK_BLUE,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_MUTED,
            cursor_color=GREEN_ACCENT,
            size_hint_y=None,
            height=dp(52),
        )

        self.key_input = TextInput(
            hint_text="AEGIS KEY Daalo",
            multiline=False,
            password=False,
            font_size=dp(15),
            padding=[dp(14), dp(14)],
            background_color=BG_DARK_BLUE,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_MUTED,
            cursor_color=GREEN_ACCENT,
            size_hint_y=None,
            height=dp(52),
        )

        self.verify_btn = StyledButton(
            text="VERIFY KEY",
            bg_color=GREEN_ACCENT,
            text_color=BG_DARK_BLUE,
        )
        self.verify_btn.bind(on_release=self.verify_key)

        form_box.add_widget(prompt_lbl)
        form_box.add_widget(self.serial_input)
        form_box.add_widget(self.key_input)
        form_box.add_widget(self.verify_btn)
        root.add_widget(form_box)

        self.status_lbl = Label(
            text="",
            font_size=dp(14),
            bold=True,
            color=RED_ESTOP,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=dp(90),
        )
        self.status_lbl.bind(size=self.status_lbl.setter("text_size"))
        root.add_widget(self.status_lbl)

        root.add_widget(BoxLayout(size_hint_y=0.2))
        self.add_widget(root)

        self._load_lock_state()

    def _get_state_path(self):
        app = App.get_running_app()
        base_dir = app.user_data_dir if app else "."
        os.makedirs(base_dir, exist_ok=True)
        return os.path.join(base_dir, "vayu_lock_state.json")

    def _load_lock_state(self):
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.failed_attempts = int(data.get("failed_attempts", 0))
                self.lock_until = float(data.get("lock_until", 0.0))
        except Exception:
            self.failed_attempts = 0
            self.lock_until = 0.0

        if self.is_locked():
            self._start_lock_timer()

    def _save_lock_state(self):
        try:
            with open(self.state_file, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "failed_attempts": self.failed_attempts,
                        "lock_until": self.lock_until,
                    },
                    f,
                )
        except Exception:
            pass

    def is_locked(self):
        return time.time() < self.lock_until

    def trigger_lockout(self):
        self.lock_until = time.time() + LOCK_DURATION_SECONDS
        self._save_lock_state()
        self._start_lock_timer()

    def _start_lock_timer(self):
        self.verify_btn.disabled = True
        self.serial_input.disabled = True
        self.key_input.disabled = True
        self._update_lock_label(0)
        if self.lock_event is None:
            self.lock_event = Clock.schedule_interval(self._update_lock_label, 1)

    def _update_lock_label(self, dt):
        remaining = int(self.lock_until - time.time())
        if remaining <= 0:
            self.lock_until = 0.0
            self.failed_attempts = 0
            self._save_lock_state()
            self.verify_btn.disabled = False
            self.serial_input.disabled = False
            self.key_input.disabled = False
            self.status_lbl.color = GREEN_ACCENT
            self.status_lbl.text = "Lock removed. Enter Robot Serial & AEGIS KEY."
            if self.lock_event is not None:
                self.lock_event.cancel()
                self.lock_event = None
            return False

        mins, secs = divmod(remaining, 60)
        self.status_lbl.color = RED_ESTOP
        self.status_lbl.text = (
            "App Locked for 5 Minutes! Contact NEXL C-CORP for New Key\n"
            f"Time Left: {mins:02d}:{secs:02d}"
        )

    def verify_key(self, instance):
        if self.is_locked():
            self._start_lock_timer()
            return

        entered_serial = self.serial_input.text.strip().upper()
        entered_key = self.key_input.text.strip()
        expected_key = ROBOT_AEGIS_KEYS.get(entered_serial)

        if expected_key is not None and entered_key == expected_key:
            self.failed_attempts = 0
            self.lock_until = 0.0
            self._save_lock_state()
            self.status_lbl.text = ""
            self.key_input.text = ""
            app = App.get_running_app()
            app.verified_serial = entered_serial
            otp_screen = self.manager.get_screen("otp_screen")
            otp_screen.reset_attempts()
            self.manager.transition = SlideTransition(direction="left")
            self.manager.current = "otp_screen"
            return

        self.failed_attempts += 1
        chances_left = MAX_FAILED_ATTEMPTS - self.failed_attempts

        if chances_left <= 0:
            self.trigger_lockout()
        else:
            self._save_lock_state()
            self.status_lbl.color = RED_ESTOP
            self.status_lbl.text = (
                f"KEY IS NOT FOR THIS ROBOT!\n{chances_left} Chance Bache Hai"
            )


class OtpScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.otp_failed_attempts = 0

        root = BoxLayout(
            orientation="vertical",
            padding=dp(22),
            spacing=dp(16),
        )
        set_bg_color(root, BG_DARK_BLUE)

        root.add_widget(BoxLayout(size_hint_y=0.12))

        header_box = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(6),
            size_hint_y=None,
            height=dp(115),
        )
        set_bg_color(header_box, CARD_BLUE)

        title_lbl = Label(
            text="6-DIGIT OTP VERIFICATION",
            font_size=dp(20),
            bold=True,
            color=GREEN_ACCENT,
            halign="center",
        )
        title_lbl.bind(size=title_lbl.setter("text_size"))

        self.serial_lbl = Label(
            text="Robot: Unbound",
            font_size=dp(13),
            bold=True,
            color=TEXT_MUTED,
            halign="center",
        )
        self.serial_lbl.bind(size=self.serial_lbl.setter("text_size"))

        header_box.add_widget(title_lbl)
        header_box.add_widget(self.serial_lbl)
        root.add_widget(header_box)

        form_box = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(14),
            size_hint_y=None,
            height=dp(215),
        )
        set_bg_color(form_box, CARD_BLUE)

        self.otp_input = TextInput(
            hint_text="6-Digit OTP Daalo",
            multiline=False,
            input_filter="int",
            font_size=dp(20),
            padding=[dp(14), dp(14)],
            background_color=BG_DARK_BLUE,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_MUTED,
            cursor_color=GREEN_ACCENT,
            size_hint_y=None,
            height=dp(56),
        )
        self.otp_input.bind(text=self._limit_otp_length)

        verify_otp_btn = StyledButton(
            text="VERIFY OTP",
            bg_color=GREEN_ACCENT,
            text_color=BG_DARK_BLUE,
        )
        verify_otp_btn.bind(on_release=self.verify_otp)

        back_btn = StyledButton(
            text="Back to Key Screen",
            bg_color=BORDER_BLUE,
            text_color=TEXT_WHITE,
        )
        back_btn.bind(on_release=self._go_key_screen)

        form_box.add_widget(self.otp_input)
        form_box.add_widget(verify_otp_btn)
        form_box.add_widget(back_btn)
        root.add_widget(form_box)

        self.status_lbl = Label(
            text="",
            font_size=dp(14),
            bold=True,
            color=RED_ESTOP,
            halign="center",
            size_hint_y=None,
            height=dp(75),
        )
        self.status_lbl.bind(size=self.status_lbl.setter("text_size"))
        root.add_widget(self.status_lbl)

        root.add_widget(BoxLayout(size_hint_y=0.25))
        self.add_widget(root)

    def _limit_otp_length(self, instance, value):
        if len(value) > 6:
            instance.text = value[:6]

    def reset_attempts(self):
        self.otp_failed_attempts = 0
        self.otp_input.text = ""
        self.status_lbl.text = ""
        app = App.get_running_app()
        self.serial_lbl.text = f"Robot: {app.verified_serial or 'Unbound'}"

    def verify_otp(self, instance):
        entered_otp = self.otp_input.text.strip()
        if entered_otp == VALID_OTP:
            self.otp_failed_attempts = 0
            self.otp_input.text = ""
            self.status_lbl.text = ""
            self.manager.transition = SlideTransition(direction="left")
            self.manager.current = "dashboard"
            return

        self.otp_failed_attempts += 1
        chances_left = MAX_FAILED_ATTEMPTS - self.otp_failed_attempts

        if chances_left <= 0:
            self.otp_input.text = ""
            key_screen = self.manager.get_screen("key_screen")
            key_screen.trigger_lockout()
            self.manager.transition = SlideTransition(direction="right")
            self.manager.current = "key_screen"
        else:
            self.status_lbl.color = RED_ESTOP
            self.status_lbl.text = f"WRONG OTP! {chances_left} Chance Bache Hai"

    def _go_key_screen(self, instance):
        self.otp_input.text = ""
        self.status_lbl.text = ""
        self.manager.transition = SlideTransition(direction="right")
        self.manager.current = "key_screen"


class DashboardScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(16))
        set_bg_color(root, BG_DARK_BLUE)

        banner = BoxLayout(
            orientation="vertical",
            padding=dp(16),
            spacing=dp(4),
            size_hint_y=None,
            height=dp(105),
        )
        set_bg_color(banner, CARD_BLUE)

        welcome = Label(
            text="VERIFIED! Welcome to VAYU 1.0",
            font_size=dp(19),
            bold=True,
            color=GREEN_ACCENT,
            halign="center",
        )
        welcome.bind(size=welcome.setter("text_size"))

        company = Label(
            text="NEXL C-CORP  |  AMR Control Center",
            font_size=dp(12),
            color=TEXT_MUTED,
            halign="center",
        )
        company.bind(size=company.setter("text_size"))

        banner.add_widget(welcome)
        banner.add_widget(company)
        root.add_widget(banner)

        self.estop_banner = Label(
            text="SYSTEM STATUS: ACTIVE",
            font_size=dp(13),
            bold=True,
            color=GREEN_ACCENT,
            size_hint_y=None,
            height=dp(36),
        )
        root.add_widget(self.estop_banner)

        btn_box = BoxLayout(orientation="vertical", spacing=dp(14), size_hint_y=None, height=dp(260))

        btn_add = StyledButton(
            text="1. Add Robot",
            bg_color=CARD_BLUE,
            text_color=TEXT_WHITE,
        )
        btn_add.bind(on_release=lambda *_: self._go("add_robot"))

        btn_show = StyledButton(
            text="2. Show Robots",
            bg_color=CARD_BLUE,
            text_color=TEXT_WHITE,
        )
        btn_show.bind(on_release=lambda *_: self._go("show_robots"))

        btn_task = StyledButton(
            text="3. Send Task",
            bg_color=GREEN_ACCENT,
            text_color=BG_DARK_BLUE,
        )
        btn_task.bind(on_release=lambda *_: self._go("send_task"))

        self.btn_estop = StyledButton(
            text="4. Emergency STOP",
            bg_color=RED_ESTOP,
            text_color=TEXT_WHITE,
        )
        self.btn_estop.bind(on_release=self.trigger_emergency_stop)

        btn_box.add_widget(btn_add)
        btn_box.add_widget(btn_show)
        btn_box.add_widget(btn_task)
        btn_box.add_widget(self.btn_estop)
        root.add_widget(btn_box)

        root.add_widget(BoxLayout(size_hint_y=1))

        btn_lock = StyledButton(
            text="Lock Console (Key Screen)",
            bg_color=BORDER_BLUE,
            text_color=TEXT_WHITE,
        )
        btn_lock.bind(on_release=lambda *_: self._go("key_screen", direction="right"))
        root.add_widget(btn_lock)

        self.add_widget(root)

    def _go(self, screen_name, direction="left"):
        self.manager.transition = SlideTransition(direction=direction)
        self.manager.current = screen_name

    def trigger_emergency_stop(self, instance):
        app = App.get_running_app()
        for robot in app.robots:
            robot["status"] = "Offline"
        app.emergency_stopped = True
        self.estop_banner.color = RED_ESTOP
        self.estop_banner.text = "EMERGENCY STOP ACTIVE - ALL ROBOTS OFFLINE"

        content = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        msg = Label(
            text="EMERGENCY STOP ENGAGED!\nAll AMR units set to Offline.",
            color=TEXT_WHITE,
            bold=True,
            halign="center",
        )
        msg.bind(size=msg.setter("text_size"))
        close_btn = StyledButton(text="OK", bg_color=RED_ESTOP, text_color=TEXT_WHITE)
        content.add_widget(msg)
        content.add_widget(close_btn)

        popup = Popup(
            title="Emergency STOP",
            content=content,
            size_hint=(0.82, 0.34),
            auto_dismiss=False,
        )
        close_btn.bind(on_release=popup.dismiss)
        popup.open()

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        if app.emergency_stopped:
            self.estop_banner.color = RED_ESTOP
            self.estop_banner.text = "EMERGENCY STOP ACTIVE - ALL ROBOTS OFFLINE"
        else:
            self.estop_banner.color = GREEN_ACCENT
            self.estop_banner.text = f"SYSTEM STATUS: ACTIVE ({len(app.robots)} Robots)"


class AddRobotScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(14))
        set_bg_color(root, BG_DARK_BLUE)

        title = Label(
            text="ADD ROBOT",
            font_size=dp(20),
            bold=True,
            color=GREEN_ACCENT,
            size_hint_y=None,
            height=dp(44),
        )
        root.add_widget(title)

        card = BoxLayout(
            orientation="vertical",
            padding=dp(18),
            spacing=dp(12),
            size_hint_y=None,
            height=dp(260),
        )
        set_bg_color(card, CARD_BLUE)

        self.name_input = TextInput(
            hint_text="Robot ka Naam (e.g. VAYU-Alpha)",
            multiline=False,
            font_size=dp(15),
            padding=[dp(12), dp(12)],
            background_color=BG_DARK_BLUE,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_MUTED,
            size_hint_y=None,
            height=dp(50),
        )

        self.id_input = TextInput(
            hint_text="Robot ID (e.g. AMR-004)",
            multiline=False,
            font_size=dp(15),
            padding=[dp(12), dp(12)],
            background_color=BG_DARK_BLUE,
            foreground_color=TEXT_WHITE,
            hint_text_color=TEXT_MUTED,
            size_hint_y=None,
            height=dp(50),
        )

        self.status_spinner = Spinner(
            text="Online",
            values=("Online", "Offline", "Working"),
            si
