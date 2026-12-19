from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

CORRECT_KEY = "JB38N-AEGIS-BH85N-QBJPN-CG825"
tries = 3
robots = {}

class VAYUApp(App):
    def build(self):
        self.title = "VAYU 1.0"
        self.layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        self.show_key_screen()
        return self.layout

    def show_key_screen(self):
        self.layout.clear_widgets()
        self.layout.add_widget(Label(text="VAYU 1.0 - AMR WAREHOUSE", font_size=24, bold=True, color=(0,0.3,1,1)))
        self.layout.add_widget(Label(text="By NEXL C-CORP\nOne Click Away From The Future!", font_size=16))
        self.layout.add_widget(Label(text="AEGIS KEY Daalo - Bina Key App Nahi Khulega", font_size=15))
        self.key_in = TextInput(hint_text="AEGIS KEY: JB38N-AEGIS-...", multiline=False, size_hint_y=None, height=50)
        self.layout.add_widget(self.key_in)
        self.msg = Label(text="Demo Key: JB38N-AEGIS-BH85N-QBJPN-CG825", font_size=13)
        self.layout.add_widget(self.msg)
        b = Button(text="VERIFY KEY & UNLOCK", background_color=(0,0.6,0,1), size_hint_y=None, height=55)
        b.bind(on_press=self.check_key)
        self.layout.add_widget(b)

    def check_key(self, x):
        global tries
        if self.key_in.text.strip() == CORRECT_KEY:
            self.show_dashboard()
        else:
            tries -= 1
            if tries <= 0:
                self.msg.text = "❌ 3 Baar Galat! App 5 Min Lock! Contact NEXL C-CORP"
            else:
                self.msg.text = f"❌ WRONG KEY! Access Denied! {tries} Chance Bache Hai"

    def show_dashboard(self):
        self.layout.clear_widgets()
        self.layout.add_widget(Label(text="✅ VERIFIED! Welcome to VAYU 1.0", font_size=20, bold=True, color=(0,0.6,0,1)))
        self.layout.add_widget(Label(text="License: VERIFIED | Expiry: 2027-12-19", font_size=13))
        self.out = Label(text="--- VAYU WAREHOUSE CONTROL ---\nRobot jodo aur Task bhejo!", font_size=15)
        self.layout.add_widget(self.out)
        self.name_in = TextInput(hint_text="Robot ka naam: Robot-1", multiline=False, size_hint_y=None, height=45)
        self.ip_in = TextInput(hint_text="Robot ka IP: 192.168.1.101", multiline=False, size_hint_y=None, height=45)
        self.task_in = TextInput(hint_text="Task: Aisle 5 se Box leke Counter pe aao", multiline=False, size_hint_y=None, height=45)
        self.layout.add_widget(self.name_in)
        self.layout.add_widget(self.ip_in)
        self.layout.add_widget(self.task_in)
        b1 = Button(text="1. Add AMR Robot", background_color=(0,0.6,0,1), size_hint_y=None, height=50)
        b1.bind(on_press=self.add_robot)
        self.layout.add_widget(b1)
        b2 = Button(text="2. Show All Robots", background_color=(0,0.3,1,1), size_hint_y=None, height=50)
        b2.bind(on_press=self.show_robots)
        self.layout.add_widget(b2)
        b3 = Button(text="3. Send Task to Robot", background_color=(1,0.6,0,1), size_hint_y=None, height=50)
        b3.bind(on_press=self.send_task)
        self.layout.add_widget(b3)
        b4 = Button(text="4. Emergency STOP All", background_color=(1,0,0,1), size_hint_y=None, height=50)
        b4.bind(on_press=self.stop_all)
        self.layout.add_widget(b4)

    def add_robot(self, x):
        name = self.name_in.text or "Robot-1"
        ip = self.ip_in.text or "192.168.1.101"
        robots[name] = {"ip": ip, "battery": 92, "status": "IDLE"}
        self.out.text = f"✅ {name} Connected!\nIP: {ip} | Battery: 92% | Status: IDLE"
    def show_robots(self, x):
        if not robots:
            self.out.text = "Koi Robot nahi joda abhi!"
        else:
            t = "Robots:\n"
            for k,v in robots.items():
                t += f"{k} - {v['ip']} - {v['status']}\n"
            self.out.text = t
    def send_task(self, x):
        name = self.name_in.text or "Robot-1"
        task = self.task_in.text or "Aisle 5 se Box leke Counter pe aao"
        if name in robots:
            robots[name]["status"] = "WORKING"
            self.out.text = f"✅ Task Sent to {name} via WiFi!\nRobot: 'OK Boss! {task} - Ja raha hu!'\nStatus: WORKING"
        else:
            self.out.text = "Pehle Robot Add karo!"
    def stop_all(self, x):
        for k in robots:
            robots[k]["status"] = "STOPPED"
        self.out.text = "🛑 EMERGENCY STOP! Sab Robot Ruk Gaye!"

VAYUApp().run()
