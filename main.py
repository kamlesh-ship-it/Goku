import traceback
from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout

class SafeBootApp(App):
    def build(self):
        # Ekdum basic UI jo kisi bhi halat mein crash nahi hogi
        Window.clearcolor = (0.1, 0.1, 0.2, 1)
        self.sv = ScrollView()
        self.lbl = Label(
            text="System Booting... Please wait 2 seconds.\nChecking device compatibility...", 
            font_size=18, halign="left", valign="top", size_hint_y=None, color=(1,1,1,1)
        )
        self.lbl.bind(width=lambda *x: self.lbl.setter('text_size')(self.lbl, (self.lbl.width, None)),
                      texture_size=lambda *x: self.lbl.setter('height')(self.lbl, self.lbl.texture_size[1] + 50))
        self.sv.add_widget(self.lbl)
        
        # 2 second delay so Kivy fully renders the screen before any heavy lifting
        Clock.schedule_once(self.load_modules, 2.0)
        return self.sv

    def load_modules(self, dt):
        try:
            self.lbl.text += "\nLoading internal modules..."
            # SAARI HEAVY LIBRARIES YAHAN LOAD HONGI TAAKI ERROR SCREEN PAR AAYE
            self.run_real_ui()

        except Exception as e:
            # Agar koi bhi Python/Import error aayi toh LAAL screen par dikhegi, app band nahi hogi!
            self.lbl.text = f"PYTHON ERROR FOUND:\n\n{traceback.format_exc()}"
            Window.clearcolor = (0.6, 0, 0, 1)

    def run_real_ui(self):
        import threading
        import time
        import os
        import hashlib
        import datetime
        import json
        import urllib.request
        import urllib.parse
        import urllib.error
        import http.cookiejar
        import base64
        import pyaes
        import random

        from kivy.uix.anchorlayout import AnchorLayout
        from kivy.uix.textinput import TextInput
        from kivy.uix.button import Button
        from kivy.uix.widget import Widget
        from kivy.uix.screenmanager import ScreenManager, Screen
        from kivy.graphics import Color, RoundedRectangle, Rectangle
        from kivy.core.clipboard import Clipboard

        self.lbl.text += "\nModules loaded successfully! Starting Main App..."

        BASE_URL = "https://ekavach.upnrhm.gov.in"
        KEY_IV_URL = f"{BASE_URL}/api/login/get-key-and-iv"
        LOGIN_URL = f"{BASE_URL}/oauth2/token"
        SECRET_SALT = "EAUTO_SECRET_KEY_2026"

        class HttpResponse:
            def __init__(self, status_code, text):
                self.status_code = status_code
                self.text = text
            def json(self):
                try: return json.loads(self.text)
                except: return {}

        class HttpSession:
            def __init__(self):
                self.cj = http.cookiejar.CookieJar()
                self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))
                self.headers = {"User-Agent": "Mozilla/5.0"}
                
            def get(self, url, timeout=15):
                req = urllib.request.Request(url, headers=self.headers, method='GET')
                try:
                    with self.opener.open(req, timeout=timeout) as resp:
                        return HttpResponse(resp.status, resp.read().decode('utf-8'))
                except urllib.error.HTTPError as e:
                    return HttpResponse(e.code, e.read().decode('utf-8') if e.fp else "")
                except Exception as e:
                    return HttpResponse(500, str(e))
                    
            def post(self, url, data=None, json_data=None, headers=None, timeout=15):
                all_headers = self.headers.copy()
                if headers: all_headers.update(headers)
                encoded_data = None
                if data is not None:
                    encoded_data = urllib.parse.urlencode(data).encode('utf-8') if isinstance(data, dict) else data.encode('utf-8')
                elif json_data is not None:
                    all_headers['Content-Type'] = 'application/json'
                    encoded_data = json.dumps(json_data).encode('utf-8')
                
                req = urllib.request.Request(url, data=encoded_data, headers=all_headers, method='POST')
                try:
                    with self.opener.open(req, timeout=timeout) as resp:
                        return HttpResponse(resp.status, resp.read().decode('utf-8'))
                except urllib.error.HTTPError as e:
                    return HttpResponse(e.code, e.read().decode('utf-8') if e.fp else "")
                except Exception as e:
                    return HttpResponse(500, str(e))

        def get_device_hwid():
            try:
                data_dir = App.get_running_app().user_data_dir
                os.makedirs(data_dir, exist_ok=True)
                hwid_file = os.path.join(data_dir, "hwid.txt")
                if os.path.exists(hwid_file):
                    with open(hwid_file, "r") as f: return f.read().strip()
                # Crash proof UUID generation for Android 11+
                random_id = str(time.time()) + str(random.randint(1000, 9999))
                hwid = hashlib.md5(random_id.encode()).hexdigest()[:12].upper()
                with open(hwid_file, "w") as f: f.write(hwid)
                return hwid
            except Exception:
                return "ERR-HWID-001"

        def get_current_time_period():
            now = datetime.datetime.now()
            return f"{now.year}-{now.month}-{1 if now.day <= 15 else 2}"

        def generate_valid_key(hwid):
            return hashlib.md5((hwid + get_current_time_period() + SECRET_SALT).encode()).hexdigest()[:8].upper()

        def encrypt_data(plain_text, key, iv):
            bs = 16
            pad_len = bs - len(plain_text) % bs
            padded_text = plain_text + chr(pad_len) * pad_len
            aes = pyaes.AESModeOfOperationCBC(key.encode('utf-8'), iv=iv.encode('utf-8'))
            encrypted = b''.join(aes.encrypt(padded_text[i:i+16]) for i in range(0, len(padded_text), 16))
            return base64.b64encode(encrypted).decode('utf-8')

        class LockScreen(Screen):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.my_hwid = get_device_hwid()
                layout = AnchorLayout(anchor_x='center', anchor_y='center')
                card = BoxLayout(orientation='vertical', padding=25, spacing=15, size_hint=(0.85, None), height=390)
                with card.canvas.before:
                    Color(0.14, 0.16, 0.22, 1)
                    self.card_rect = RoundedRectangle(size=card.size, pos=card.pos, radius=[20])
                card.bind(size=lambda i, v: setattr(self.card_rect, 'size', v),
                          pos=lambda i, v: setattr(self.card_rect, 'pos', v))
                
                top_row = BoxLayout(size_hint_y=None, height=40)
                title_lbl = Label(text="Andres", font_size=24, bold=True, halign='left')
                title_lbl.bind(size=title_lbl.setter('text_size'))
                top_row.add_widget(title_lbl)
                top_row.add_widget(Label(text="  LOCKED  ", font_size=12, bold=True, color=(0.9, 0.3, 0.3, 1), size_hint=(None, None), size=(80, 30)))
                card.add_widget(top_row)
                
                card.add_widget(Label(text="Automatic Ncd Bot (15-Days Valid)", font_size=12, color=(0.5, 0.6, 0.7, 1), size_hint_y=None, height=20))
                self.key_input = TextInput(hint_text='Enter 15-Day Secret Key...', password=True, multiline=False, size_hint_y=None, height=50)
                card.add_widget(self.key_input)
                
                self.hwid_lbl = Label(text=f"HWID: {self.my_hwid} (Tap to Copy)", font_size=11, color=(0.4, 0.7, 1, 1), size_hint_y=None, height=25)
                card.add_widget(self.hwid_lbl)
                
                btn_row = BoxLayout(size_hint_y=None, height=45, spacing=10)
                get_key_btn = Button(text='GET KEY', background_color=(0.25, 0.28, 0.36, 1), bold=True)
                get_key_btn.bind(on_press=self.copy_hwid)
                login_btn = Button(text='LOGIN', background_color=(0.1, 0.7, 0.35, 1), bold=True)
                login_btn.bind(on_press=self.verify_key)
                
                btn_row.add_widget(get_key_btn)
                btn_row.add_widget(login_btn)
                card.add_widget(btn_row)
                layout.add_widget(card)
                self.add_widget(layout)

            def copy_hwid(self, instance):
                Clipboard.copy(self.my_hwid)
                self.hwid_lbl.text = "✅ HWID Copied!"

            def verify_key(self, instance):
                if self.key_input.text.strip().upper() == generate_valid_key(self.my_hwid):
                    self.manager.current = 'dashboard'
                else:
                    self.hwid_lbl.text = "❌ Invalid Key!"
                    self.hwid_lbl.color = (1, 0.3, 0.3, 1)

        class DashboardScreen(Screen):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.is_running = False
                root_box = BoxLayout(orientation='vertical', padding=20, spacing=15)
                root_box.add_widget(Label(text="E-Auto Automation Pro", font_size=22, bold=True, size_hint_y=None, height=50))

                status_card = BoxLayout(orientation='vertical', padding=15, size_hint_y=None, height=85)
                with status_card.canvas.before:
                    Color(0.13, 0.15, 0.2, 1)
                    self.card_rect = RoundedRectangle(size=status_card.size, pos=status_card.pos, radius=[12])
                status_card.bind(size=lambda i, v: setattr(self.card_rect, 'size', v),
                                 pos=lambda i, v: setattr(self.card_rect, 'pos', v))
                
                self.status_label = Label(text="● Ready", font_size=14, halign='left', valign='middle')
                self.status_label.bind(size=self.status_label.setter('text_size'))
                status_card.add_widget(self.status_label)
                root_box.add_widget(status_card)

                self.u_in = TextInput(hint_text='Username', multiline=False, size_hint_y=None, height=50)
                self.p_in = TextInput(hint_text='Password', password=True, multiline=False, size_hint_y=None, height=50)
                root_box.add_widget(self.u_in)
                root_box.add_widget(self.p_in)
                root_box.add_widget(Widget())

                btn_layout = BoxLayout(size_hint_y=None, height=55, spacing=15)
                self.run_btn = Button(text='▶ RUN', background_color=(0.1, 0.75, 0.35, 1), bold=True)
                self.run_btn.bind(on_press=self.start_screening)
                self.stop_btn = Button(text='⏹ STOP', background_color=(0.85, 0.2, 0.2, 1), bold=True)
                self.stop_btn.bind(on_press=self.stop_screening)
                btn_layout.add_widget(self.run_btn)
                btn_layout.add_widget(self.stop_btn)
                
                root_box.add_widget(btn_layout)
                self.add_widget(root_box)

            def update_status(self, text):
                Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', text))

            def start_screening(self, instance):
                if not self.is_running:
                    u = self.u_in.text.strip()
                    p = self.p_in.text.strip()
                    if not u or not p:
                        self.update_status("⚠️ Details fill karein!")
                        return
                    self.is_running = True
                    self.update_status("🔄 Starting...")
                    threading.Thread(target=self.run_task, args=(u, p), daemon=True).start()

            def stop_screening(self, instance):
                self.is_running = False
                self.update_status("🛑 Stopped.")

            def run_task(self, u, p):
                s = HttpSession()
                try:
                    k_res = s.get(KEY_IV_URL)
                    if k_res.status_code != 200:
                        self.update_status("❌ Key Error")
                        self.is_running = False
                        return
                    kd = k_res.json()
                    ak = kd.get("loginEncryptionKey") or kd.get("key")
                    iv = kd.get("initVector") or kd.get("iv")
                    eu = encrypt_data(u, ak, iv)
                    ep = encrypt_data(p, ak, iv)
                    login_payload = {"grant_type": "password", "username": eu, "password": ep, "client_id": "imtecho-ui", "client_secret": "imtecho-ui-secret"}
                    l_res = s.post(LOGIN_URL, data=login_payload)
                    if l_res.status_code == 200:
                        s.headers.update({"Authorization": f"Bearer {l_res.json().get('access_token')}"})
                        self.update_status("✅ Login Success!")
                    else:
                        self.update_status("❌ Login Fail!")
                        self.is_running = False
                        return
                        
                    offset, limit, total = 0, 50, 0
                    while self.is_running:
                        list_res = s.get(f"{BASE_URL}/api/ncd/members?limit={limit}&offset={offset}&roleName=FHW")
                        if list_res.status_code == 200:
                            pts = list_res.json()
                            if not pts: break
                            total += len(pts)
                            self.update_status(f"⚡ Offset {offset} Done! Total: {total}")
                            if len(pts) < limit: break
                            offset += limit
                            time.sleep(1)
                        else:
                            self.update_status("❌ API Error")
                            break
                except Exception as e:
                    self.update_status(f"❌ Err: {str(e)[:20]}")
                self.is_running = False

        # Buildozer ke purane root element ko theek se replace karna
        Window.clearcolor = (0.08, 0.09, 0.12, 1)
        sm = ScreenManager()
        sm.add_widget(LockScreen(name='lock'))
        sm.add_widget(DashboardScreen(name='dashboard'))
        self.sv.clear_widgets()
        self.sv.add_widget(sm)

if __name__ == '__main__':
    SafeBootApp().run()
