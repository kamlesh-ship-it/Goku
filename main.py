import traceback

try:
    import threading
    import time
    import os
    import uuid
    import hashlib
    import datetime
    import json
    import urllib.request
    import urllib.parse
    import urllib.error
    import http.cookiejar
    import base64
    import pyaes

    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.anchorlayout import AnchorLayout
    from kivy.uix.label import Label
    from kivy.uix.textinput import TextInput
    from kivy.uix.button import Button
    from kivy.uix.widget import Widget
    from kivy.uix.screenmanager import ScreenManager, Screen
    from kivy.clock import Clock
    from kivy.graphics import Color, RoundedRectangle, Rectangle
    from kivy.core.clipboard import Clipboard

    BASE_URL = "https://ekavach.upnrhm.gov.in"
    KEY_IV_URL = f"{BASE_URL}/api/login/get-key-and-iv"
    LOGIN_URL = f"{BASE_URL}/oauth2/token"
    SECRET_SALT = "EAUTO_SECRET_KEY_2026"

    class HttpResponse:
        def __init__(self, status_code, text):
            self.status_code = status_code
            self.text = text

        def json(self):
            try:
                return json.loads(self.text)
            except Exception:
                return {}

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
                body = e.read().decode('utf-8') if e.fp else ""
                return HttpResponse(e.code, body)
            except Exception as e:
                return HttpResponse(500, str(e))

        def post(self, url, data=None, json_data=None, headers=None, timeout=15):
            all_headers = self.headers.copy()
            if headers:
                all_headers.update(headers)
            encoded_data = None
            if data is not None:
                if isinstance(data, dict):
                    encoded_data = urllib.parse.urlencode(data).encode('utf-8')
                elif isinstance(data, str):
                    encoded_data = data.encode('utf-8')
            elif json_data is not None:
                all_headers['Content-Type'] = 'application/json'
                encoded_data = json.dumps(json_data).encode('utf-8')

            req = urllib.request.Request(url, data=encoded_data, headers=all_headers, method='POST')
            try:
                with self.opener.open(req, timeout=timeout) as resp:
                    return HttpResponse(resp.status, resp.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                body = e.read().decode('utf-8') if e.fp else ""
                return HttpResponse(e.code, body)
            except Exception as e:
                return HttpResponse(500, str(e))

    def get_device_hwid():
        try:
            data_dir = App.get_running_app().user_data_dir
            os.makedirs(data_dir, exist_ok=True)
            hwid_file = os.path.join(data_dir, "hwid.txt")
            if os.path.exists(hwid_file):
                with open(hwid_file, "r") as f:
                    return f.read().strip()
            
            # Safe UUID generation (avoids Android 11+ crash)
            raw_id = str(uuid.uuid4())
            hwid = hashlib.md5(raw_id.encode()).hexdigest()[:12].upper()
            with open(hwid_file, "w") as f:
                f.write(hwid)
            return hwid
        except Exception as e:
            return "ERR-HWID-001"

    def get_current_time_period():
        now = datetime.datetime.now()
        half = 1 if now.day <= 15 else 2
        return f"{now.year}-{now.month}-{half}"

    def generate_valid_key(hwid):
        period = get_current_time_period()
        combined = hwid + period + SECRET_SALT
        return hashlib.md5(combined.encode()).hexdigest()[:8].upper()

    def encrypt_data(plain_text, key, iv):
        bs = 16
        pad_len = bs - len(plain_text) % bs
        padding = chr(pad_len) * pad_len
        padded_text = plain_text + padding
        
        aes = pyaes.AESModeOfOperationCBC(key.encode('utf-8'), iv=iv.encode('utf-8'))
        encrypted = b''
        for i in range(0, len(padded_text), 16):
            encrypted += aes.encrypt(padded_text[i:i+16])
        return base64.b64encode(encrypted).decode('utf-8')


    # --- SCREEN 1: LOCK SCREEN ---
    class LockScreen(Screen):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.my_hwid = get_device_hwid()
            
            layout = AnchorLayout(anchor_x='center', anchor_y='center')
            with layout.canvas.before:
                Color(0.08, 0.09, 0.12, 1)
                self.bg_rect = Rectangle(size=(2000, 2000), pos=(-500, -500))
            
            card = BoxLayout(orientation='vertical', padding=25, spacing=15, size_hint=(0.85, None), height=390)
            with card.canvas.before:
                Color(0.14, 0.16, 0.22, 1)
                self.card_rect = RoundedRectangle(size=card.size, pos=card.pos, radius=[20])
            card.bind(size=self.update_card, pos=self.update_card)
            
            top_row = BoxLayout(size_hint_y=None, height=40)
            title_lbl = Label(text="Andres", font_size=24, bold=True, color=(1, 1, 1, 1), halign='left')
            title_lbl.bind(size=title_lbl.setter('text_size'))
            locked_lbl = Label(text="  LOCKED  ", font_size=12, bold=True, color=(0.9, 0.3, 0.3, 1), size_hint=(None, None), size=(80, 30))
            top_row.add_widget(title_lbl)
            top_row.add_widget(locked_lbl)
            card.add_widget(top_row)
            
            sub_lbl = Label(text="Automatic Ncd Bot (15-Days Valid)", font_size=12, color=(0.5, 0.6, 0.7, 1), halign='left', size_hint_y=None, height=20)
            sub_lbl.bind(size=sub_lbl.setter('text_size'))
            card.add_widget(sub_lbl)
            card.add_widget(Widget(size_hint_y=None, height=5))
            
            self.key_input = TextInput(
                hint_text='Enter 15-Day Secret Key...',
                password=True,
                multiline=False,
                size_hint_y=None,
                height=50,
                background_color=(0.18, 0.20, 0.28, 1),
                foreground_color=(1, 1, 1, 1),
                hint_text_color=(0.5, 0.5, 0.6, 1),
                padding=[15, 15, 15, 15]
            )
            card.add_widget(self.key_input)
            
            self.hwid_lbl = Label(text=f"HWID: {self.my_hwid} (Tap to Copy)", font_size=11, color=(0.4, 0.7, 1, 1), halign='center', size_hint_y=None, height=25)
            card.add_widget(self.hwid_lbl)
            card.add_widget(Widget(size_hint_y=None, height=10))
            
            btn_row = BoxLayout(size_hint_y=None, height=45, spacing=10)
            get_key_btn = Button(text='GET KEY', background_normal='', background_color=(0.25, 0.28, 0.36, 1), color=(1,1,1,1), bold=True)
            get_key_btn.bind(on_press=self.copy_hwid)
            
            login_btn = Button(text='LOGIN', background_normal='', background_color=(0.1, 0.7, 0.35, 1), color=(1,1,1,1), bold=True)
            login_btn.bind(on_press=self.verify_key)
            
            btn_row.add_widget(get_key_btn)
            btn_row.add_widget(login_btn)
            card.add_widget(btn_row)
            layout.add_widget(card)
            self.add_widget(layout)

        def update_card(self, *args):
            self.card_rect.size = args[0]
            self.card_rect.pos = args[1]

        def copy_hwid(self, instance):
            Clipboard.copy(self.my_hwid)
            self.hwid_lbl.text = "✅ HWID Copied to Clipboard!"
            self.hwid_lbl.color = (0.2, 0.9, 0.4, 1)

        def verify_key(self, instance):
            entered_key = self.key_input.text.strip().upper()
            if entered_key == generate_valid_key(self.my_hwid):
                self.manager.current = 'dashboard'
            else:
                self.hwid_lbl.text = "❌ Invalid ya Expired Key!"
                self.hwid_lbl.color = (1, 0.3, 0.3, 1)


    # --- SCREEN 2: MAIN DASHBOARD ---
    class DashboardScreen(Screen):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.is_running = False
            
            root = BoxLayout(orientation='vertical', padding=20, spacing=15)
            with root.canvas.before:
                Color(0.08, 0.09, 0.12, 1)
                self.bg_rect = Rectangle(size=(2000, 2000), pos=(-500, -500))

            header = BoxLayout(orientation='vertical', size_hint_y=None, height=50)
            title = Label(text="E-Auto Automation Pro", font_size=22, bold=True, color=(0.9, 0.95, 1, 1))
            header.add_widget(title)
            root.add_widget(header)

            status_card = BoxLayout(orientation='vertical', padding=15, size_hint_y=None, height=85)
            with status_card.canvas.before:
                Color(0.13, 0.15, 0.2, 1)
                self.card_rect = RoundedRectangle(size=status_card.size, pos=status_card.pos, radius=[12])
            status_card.bind(size=self.update_card, pos=self.update_card)
            
            self.status_title = Label(text="STATUS: IDLE", font_size=11, color=(0.4, 0.8, 1, 1), bold=True, halign='left', size_hint_y=None, height=20)
            self.status_title.bind(size=self.status_title.setter('text_size'))
            self.status_label = Label(text="● Ready to start screening process.", font_size=14, color=(0.8, 0.9, 1, 1), halign='left', valign='middle')
            self.status_label.bind(size=self.status_label.setter('text_size'))
            status_card.add_widget(self.status_title)
            status_card.add_widget(self.status_label)
            root.add_widget(status_card)

            form_layout = BoxLayout(orientation='vertical', spacing=10, size_hint_y=None, height=120)
            self.username_input = TextInput(hint_text='eKavach Username', multiline=False, size_hint_y=None, height=50, background_color=(0.15, 0.17, 0.22, 1), foreground_color=(1, 1, 1, 1), padding=[15, 12, 15, 12])
            self.password_input = TextInput(hint_text='eKavach Password', password=True, multiline=False, size_hint_y=None, height=50, background_color=(0.15, 0.17, 0.22, 1), foreground_color=(1, 1, 1, 1), padding=[15, 12, 15, 12])
            form_layout.add_widget(self.username_input)
            form_layout.add_widget(self.password_input)
            root.add_widget(form_layout)
            root.add_widget(Widget())

            btn_layout = BoxLayout(size_hint_y=None, height=55, spacing=15)
            self.run_btn = Button(text='▶ RUN', background_normal='', background_color=(0.1, 0.75, 0.35, 1), color=(1,1,1,1), bold=True)
            self.run_btn.bind(on_press=self.start_screening)
            self.stop_btn = Button(text='⏹ STOP', background_normal='', background_color=(0.85, 0.2, 0.2, 1), color=(1,1,1,1), bold=True)
            self.stop_btn.bind(on_press=self.stop_screening)
            btn_layout.add_widget(self.run_btn)
            btn_layout.add_widget(self.stop_btn)
            
            root.add_widget(btn_layout)
            self.add_widget(root)

        def update_card(self, *args):
            self.card_rect.size = args[0]
            self.card_rect.pos = args[1]

        def update_status(self, text):
            Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', text))

        def start_screening(self, instance):
            if not self.is_running:
                username = self.username_input.text.strip()
                password = self.password_input.text.strip()
                if not username or not password:
                    self.update_status("⚠️ Username aur Password bharein!")
                    return
                self.is_running = True
                self.update_status("🔄 Connecting & Logging in...")
                threading.Thread(target=self.run_task, args=(username, password), daemon=True).start()

        def stop_screening(self, instance):
            self.is_running = False
            self.update_status("🛑 Process rok diya gaya hai.")

        def run_task(self, my_username, my_password):
            session = HttpSession()
            try:
                key_res = session.get(KEY_IV_URL, timeout=15)
                if key_res.status_code == 200:
                    key_data = key_res.json()
                    aes_key = key_data.get("loginEncryptionKey") or key_data.get("key")
                    init_vector = key_data.get("initVector") or key_data.get("iv")
                else:
                    self.update_status(f"❌ Key Error: {key_res.status_code}")
                    self.is_running = False
                    return
            except Exception as e:
                self.update_status(f"❌ Connection Error: {str(e)[:20]}")
                self.is_running = False
                return

            try:
                encrypted_user = encrypt_data(my_username, aes_key, init_vector)
                encrypted_pass = encrypt_data(my_password, aes_key, init_vector)
            except Exception as e:
                self.update_status(f"❌ Encryption Error: {str(e)[:20]}")
                self.is_running = False
                return

            login_payload = {
                "grant_type": "password",
                "username": encrypted_user,
                "password": encrypted_pass,
                "loginas": "",
                "client_id": "imtecho-ui",
                "client_secret": "imtecho-ui-secret"
            }

            try:
                login_res = session.post(LOGIN_URL, data=login_payload, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15)
            except Exception as e:
                self.update_status(f"❌ Login Network Error: {str(e)[:20]}")
                self.is_running = False
                return

            if login_res.status_code == 200:
                access_token = login_res.json().get("access_token")
                self.update_status("✅ Login Successful! Screening chal rahi hai...")
                session.headers.update({"Content-Type": "application/json", "Authorization": f"Bearer {access_token}"})
            else:
                self.update_status(f"❌ Login Fail! Status: {login_res.status_code}")
                self.is_running = False
                return

            offset = 0
            limit = 50
            total_screened = 0
            while self.is_running:
                paginated_url = f"{BASE_URL}/api/ncd/members?limit={limit}&offset={offset}&roleName=FHW"
                try:
                    list_res = session.get(paginated_url, timeout=15)
                    if list_res.status_code == 200:
                        patients_data = list_res.json()
                        if not patients_data:
                            self.update_status(f"🎉 Completed! Total screened: {total_screened}")
                            break
                        for patient in patients_data:
                            if not self.is_running: break
                            total_screened += 1
                            time.sleep(0.2)
                        if not self.is_running: break
                        self.update_status(f"⚡ Offset {offset} done! Total: {total_screened}")
                        if len(patients_data) < limit: break
                        offset += limit
                        time.sleep(0.5)
                    else:
                        self.update_status(f"❌ Fetch Error: {list_res.status_code}")
                        break
                except Exception:
                    time.sleep(2)
                    continue

            self.is_running = False

    class EAutoApp(App):
        def build(self):
            self.title = "E-Auto Pro"
            sm = ScreenManager()
            sm.add_widget(LockScreen(name='lock'))
            sm.add_widget(DashboardScreen(name='dashboard'))
            return sm

    if __name__ == '__main__':
        EAutoApp().run()


# --- ANTI-CRASH SYSTEM ---
# Agar upar wale code mein koi module miss hua ya phone mein error aayi,
# toh app crash hone ke bajaye screen par error dikhayegi!
except Exception as e:
    err_msg = traceback.format_exc()
    from kivy.app import App
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView
    from kivy.core.window import Window

    class ErrorApp(App):
        def build(self):
            Window.clearcolor = (0.1, 0.1, 0.1, 1)
            sv = ScrollView(size_hint=(1, 1))
            lbl = Label(text=f"CRASH REPORT (Screenshot bhejein):\n\n{err_msg}", color=(1, 0.3, 0.3, 1), font_size=14, halign='left', valign='top', size_hint_y=None)
            lbl.bind(width=lambda *x: lbl.setter('text_size')(lbl, (lbl.width, None)), texture_size=lambda *x: lbl.setter('height')(lbl, lbl.texture_size[1]))
            sv.add_widget(lbl)
            return sv

    if __name__ == '__main__':
        ErrorApp().run()
