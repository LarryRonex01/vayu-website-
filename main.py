from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Rectangle
from kivy.metrics import dp
from kivy.utils import get_color_from_hex


# Modern high-contrast light palette (no terminal black screen)
BG_APP = get_color_from_hex("#F4F7FB")
BG_CARD = get_color_from_hex("#FFFFFF")
NAVY = get_color_from_hex("#0C1732")
MUTED = get_color_from_hex("#5A6577")
BORDER = get_color_from_hex("#E2E8F0")

BLUE = get_color_from_hex("#0067C5")
GREEN = get_color_from_hex("#22C55E")
RED = get_color_from_hex("#DC2626")
PURPLE = get_color_from_hex("#7C3AED")
SLATE_BTN = get_color_from_hex("#475569")


class CardBox(BoxLayout):
    def __init__(self, bg_color=BG_CARD, radius=12, border_color=BORDER, **kwargs):
        super().__init__(**kwargs)
        self._bg_color = bg_color
        self._radius = radius
        self._border_color = border_color
        with self.canvas.before:
            Color(*self._border_color)
            self._border_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(radius)])
            Color(*self._bg_color)
            self._bg_rect = RoundedRectangle(
                pos=(self.x + dp(1), self.y + dp(1)),
                size=(max(0, self.width - dp(2)), max(0, self.height - dp(2))),
                radius=[dp(max(1, radius - 1))],
            )
        self.bind(pos=self._update_canvas, size=self._update_canvas)

    def _update_canvas(self, *args):
        self._border_rect.pos = self.pos
        self._border_rect.size = self.size
        self._bg_rect.pos = (self.x + dp(1), self.y + dp(1))
        self._bg_rect.size = (max(0, self.width - dp(2)), max(0, self.height - dp(2)))


class ActionButton(Button):
    def __init__(self, bg_color=BLUE, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (1, 1, 1, 1)
        self.font_size = dp(14)
        self.bold = True
        self._bg = bg_color
        with self.canvas.before:
            Color(*self._bg)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size


class VayuAMRController:
    """Core state for VAYU 1.0 AMR Warehouse Edition."""

    def __init__(self):
        self.license_key = "VAYU-10-PRO-INDIA"
        self.e_stop = False
        self.robots = {
            "AMR-01": {"zone": "Zone A", "battery": 94, "status": "Idle", "task": "None"},
            "AMR-07": {"zone": "Zone B", "battery": 78, "status": "En route", "task": "Pick #12 (ETA 02:14)"},
        }

    def add_robot(self, robot_id: str, zone: str, battery: int = 100):
        robot_id = robot_id.strip().upper()
        zone = zone.strip() or "Zone A"
        battery = max(0, min(100, battery))
        self.robots[robot_id] = {
            "zone": zone,
            "battery": battery,
            "status": "Emergency Stop" if self.e_stop else "Idle",
            "task": "None",
        }
        return f"{robot_id} added in {zone} ({battery}%)."

    def send_task(self, robot_id: str, task: str):
        if self.e_stop:
            return False, "Emergency Stop active! Reset/clear stop before dispatching tasks."
        if robot_id not in self.robots:
            return False, f"Robot '{robot_id}' not found."
        self.robots[robot_id]["status"] = "En route"
        self.robots[robot_id]["task"] = task.strip() or "Transport Pallet"
        return True, f"Task assigned to {robot_id}: {self.robots[robot_id]['task']}"

    def emergency_stop(self):
        self.e_stop = not self.e_stop
        for r in self.robots.values():
            r["status"] = "Emergency Stop" if self.e_stop else "Idle"
            if self.e_stop:
                r["task"] = "HALTED"
            elif r["task"] == "HALTED":
                r["task"] = "None"
        return "EMERGENCY STOP ENGAGED — All robots halted." if self.e_stop else "Emergency Stop cleared — Fleet ready."

    def check_key(self):
        valid = bool(self.license_key and self.license_key.startswith("VAYU-"))
        return valid, f"Key: {self.license_key}\nStatus: {'ACTIVE (Warehouse Pro)' if valid else 'INVALID'}"


class VayuRoot(BoxLayout):
    def __init__(self, controller: VayuAMRController, **kwargs):
        super().__init__(orientation="vertical", padding=dp(16), spacing=dp(14), **kwargs)
        self.controller = controller

        with self.canvas.before:
            Color(*BG_APP)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        # Header
        header = CardBox(orientation="horizontal", padding=dp(14), spacing=dp(10), size_hint_y=None, height=dp(68))
        title_box = BoxLayout(orientation="vertical")
        title_box.add_widget(Label(
            text="VAYU 1.0  |  AMR Warehouse Edition",
            color=NAVY, bold=True, font_size=dp(18), halign="left", valign="middle",
            text_size=(None, None)
        ))
        self.status_banner = Label(
            text="Fleet Status: NOMINAL  •  2 Robots Online",
            color=GREEN, bold=True, font_size=dp(12), halign="left", valign="middle"
        )
        title_box.add_widget(self.status_banner)
        header.add_widget(title_box)
        self.add_widget(header)

        # 6-Button Menu Grid (Exact 1-6 order)
        menu_grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(176))

        btn_add = ActionButton(text="1. Add Robot", bg_color=BLUE)
        btn_add.bind(on_release=lambda *_: self.open_add_robot_popup())

        btn_show = ActionButton(text="2. Show Robots", bg_color=PURPLE)
        btn_show.bind(on_release=lambda *_: self.render_robots_view())

        btn_task = ActionButton(text="3. Send Task", bg_color=GREEN)
        btn_task.bind(on_release=lambda *_: self.open_send_task_popup())

        btn_estop = ActionButton(text="4. Emergency Stop", bg_color=RED)
        btn_estop.bind(on_release=lambda *_: self.toggle_estop())

        btn_key = ActionButton(text="5. Check Key", bg_color=SLATE_BTN)
        btn_key.bind(on_release=lambda *_: self.open_check_key_popup())

        btn_exit = ActionButton(text="6. Exit", bg_color=NAVY)
        btn_exit.bind(on_release=lambda *_: App.get_running_app().stop())

        for b in (btn_add, btn_show, btn_task, btn_estop, btn_key, btn_exit):
            menu_grid.add_widget(b)

        self.add_widget(menu_grid)

        # Dynamic Fleet / Activity Card Area
        content_card = CardBox(orientation="vertical", padding=dp(14), spacing=dp(8))
        self.section_label = Label(
            text="Active Fleet Overview",
            color=NAVY, bold=True, font_size=dp(15),
            size_hint_y=None, height=dp(28), halign="left"
        )
        self.section_label.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        content_card.add_widget(self.section_label)

        self.scroll = ScrollView(do_scroll_x=False)
        self.list_container = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None)
        self.list_container.bind(minimum_height=self.list_container.setter("height"))
        self.scroll.add_widget(self.list_container)
        content_card.add_widget(self.scroll)

        self.add_widget(content_card)
        self.render_robots_view()

    def _sync_bg(self, *args):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _toast(self, title: str, message: str):
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(12))
        lbl = Label(text=message, color=NAVY, font_size=dp(14), halign="center", valign="middle")
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
        ok_btn = ActionButton(text="OK", bg_color=BLUE, size_hint_y=None, height=dp(44))
        box.add_widget(lbl)
        box.add_widget(ok_btn)
        popup = Popup(title=title, content=box, size_hint=(0.85, 0.38), auto_dismiss=False)
        ok_btn.bind(on_release=popup.dismiss)
        popup.open()

    def update_banner(self):
        count = len(self.controller.robots)
        if self.controller.e_stop:
            self.status_banner.text = f"EMERGENCY STOP ACTIVE  •  {count} Robots Halted"
            self.status_banner.color = RED
        else:
            self.status_banner.text = f"Fleet Status: NOMINAL  •  {count} Robots Online"
            self.status_banner.color = GREEN

    def render_robots_view(self):
        self.section_label.text = "Fleet Robots (2. Show Robots)"
        self.list_container.clear_widgets()
        self.update_banner()

        for rid, info in self.controller.robots.items():
            row = CardBox(orientation="horizontal", padding=dp(12), spacing=dp(10), size_hint_y=None, height=dp(76))
            left = BoxLayout(orientation="vertical")
            lbl_top = Label(
                text=f"{rid}  •  {info['zone']}",
                color=NAVY, bold=True, font_size=dp(15), halign="left"
            )
            lbl_top.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
            lbl_sub = Label(
                text=f"Status: {info['status']}  |  Task: {info['task']}",
                color=MUTED, font_size=dp(12.5), halign="left"
            )
            lbl_sub.bind(size=lambda inst, val: setattr(inst, "text_size", (val[0], None)))
            left.add_widget(lbl_top)
            left.add_widget(lbl_sub)

            bat = Label(
                text=f"{info['battery']}%",
                color=GREEN if info["battery"] >= 40 else RED,
                bold=True, font_size=dp(16), size_hint_x=None, width=dp(62)
            )
            row.add_widget(left)
            row.add_widget(bat)
            self.list_container.add_widget(row)

    def open_add_robot_popup(self):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        id_input = TextInput(hint_text="Robot ID (e.g. AMR-08)", multiline=False, size_hint_y=None, height=dp(44))
        zone_input = TextInput(hint_text="Zone (e.g. Zone C - Dispatch)", multiline=False, size_hint_y=None, height=dp(44))
        bat_input = TextInput(text="100", hint_text="Battery % (0-100)", multiline=False, size_hint_y=None, height=dp(44))

        btns = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        cancel_btn = ActionButton(text="Cancel", bg_color=SLATE_BTN)
        save_btn = ActionButton(text="Add Robot", bg_color=BLUE)
        btns.add_widget(cancel_btn)
        btns.add_widget(save_btn)

        for w in (id_input, zone_input, bat_input, btns):
            box.add_widget(w)

        popup = Popup(title="1. Add Robot", content=box, size_hint=(0.9, 0.56))
        cancel_btn.bind(on_release=popup.dismiss)

        def _save(*_):
            rid = id_input.text.strip()
            if not rid:
                self._toast("Error", "Please enter a Robot ID.")
                return
            try:
                bat = int(bat_input.text.strip() or "100")
            except ValueError:
                bat = 100
            msg = self.controller.add_robot(rid, zone_input.text, bat)
            popup.dismiss()
            self.render_robots_view()
            self._toast("Robot Added", msg)

        save_btn.bind(on_release=_save)
        popup.open()

    def open_send_task_popup(self):
        if not self.controller.robots:
            self._toast("No Robots", "Add a robot first.")
            return

        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        default_id = next(iter(self.controller.robots.keys()))
        id_input = TextInput(text=default_id, hint_text="Robot ID", multiline=False, size_hint_y=None, height=dp(44))
        task_input = TextInput(hint_text="Task (e.g. Pick 6 boxes from Rack A4)", multiline=False, size_hint_y=None, height=dp(44))

        btns = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(44))
        cancel_btn = ActionButton(text="Cancel", bg_color=SLATE_BTN)
        send_btn = ActionButton(text="Dispatch", bg_color=GREEN)
        btns.add_widget(cancel_btn)
        btns.add_widget(send_btn)

        for w in (id_input, task_input, btns):
            box.add_widget(w)

        popup = Popup(title="3. Send Task", content=box, size_hint=(0.9, 0.48))
        cancel_btn.bind(on_release=popup.dismiss)

        def _send(*_):
            ok, msg = self.controller.send_task(id_input.text.strip().upper(), task_input.text)
            popup.dismiss()
            self.render_robots_view()
            self._toast("Task Status" if ok else "Blocked", msg)

        send_btn.bind(on_release=_send)
        popup.open()

    def toggle_estop(self):
        msg = self.controller.emergency_stop()
        self.render_robots_view()
        self._toast("4. Emergency Stop", msg)

    def open_check_key_popup(self):
        _, msg = self.controller.check_key()
        self._toast("5. Check Key", msg)


class VayuAMRApp(App):
    def build(self):
        self.title = "VAYU 1.0 — AMR Controller"
        Window.clearcolor = BG_APP
        controller = VayuAMRController()
        return VayuRoot(controller)


if __name__ == "__main__":
    VayuAMRApp().run()

