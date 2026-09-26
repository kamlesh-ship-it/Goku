import traceback
from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.metrics import dp

class SafeBootApp(App):
    def build(self):
        Window.clearcolor = (0.08, 0.09, 0.12, 1)
        self.sv = ScrollView()
        self.lbl = Label(
            text="Initializing System...\nPlease wait.", 
            font_size=dp(18), halign="center", valign="middle", size_hint_y=None, color=(0.8,0.9,1,1)
        )
        self.lbl.bind(width=lambda *x: self.lbl.setter('text_size')(self.lbl, (self.lbl.width, None)),
                      texture_size=lambda *x: self.lbl.setter('height')(self.lbl, self.lbl.texture_size[1] + dp(50)))
        self.sv.add_widget(self.lbl)
        
        Clock.schedule_once(self.load_modules, 1.0)
        return self.sv

    def load_modules(self, dt):
        try:
            self.run_real_ui()
        except Exception as e:
            self.lbl.text = f"CRASH DETECTED:\n\n{traceback.format_exc()}"
            Window.clearcolor = (0.6, 0, 0, 1)

    def run_real_ui(self):
        import threading
        import time
        import os
        import hashlib
        import datetime
        import json
        import requests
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

        BASE_URL = "https://ekavach.upnrhm.gov.in"
        KEY_IV_URL = f"{BASE_URL}/api/login/get-key-and-iv"
        LOGIN_URL = f"{BASE_URL}/oauth2/token"
        SAVE_URL = f"{BASE_URL}/ncd/save"
        SECRET_SALT = "EAUTO_SECRET_KEY_2026"

        def get_device_hwid():
            try:
                data_dir = App.get_running_app().user_data_dir
                os.makedirs(data_dir, exist_ok=True)
                hwid_file = os.path.join(data_dir, "hwid.txt")
                if os.path.exists(hwid_file):
                    with open(hwid_file, "r") as f: return f.read().strip()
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
                
                card = BoxLayout(orientation='vertical', padding=dp(25), spacing=dp(15), size_hint=(0.85, None))
                card.bind(minimum_height=card.setter('height'))
                
                with card.canvas.before:
                    Color(0.14, 0.16, 0.22, 1)
                    self.card_rect = RoundedRectangle(radius=[dp(15)])
                card.bind(size=lambda i, v: setattr(self.card_rect, 'size', v),
                          pos=lambda i, v: setattr(self.card_rect, 'pos', v))
                
                top_row = BoxLayout(size_hint_y=None, height=dp(40))
                title_lbl = Label(text="Luther", font_size=dp(22), bold=True, halign='left')
                title_lbl.bind(size=title_lbl.setter('text_size'))
                top_row.add_widget(title_lbl)
                top_row.add_widget(Label(text="LOCKED", font_size=dp(12), bold=True, color=(0.9, 0.3, 0.3, 1), size_hint_x=None, width=dp(70)))
                card.add_widget(top_row)
                
                sub_lbl = Label(text="Automatic Ncd Bot (15-Days Valid)", font_size=dp(12), color=(0.6, 0.7, 0.8, 1), halign='left', size_hint_y=None, height=dp(20))
                sub_lbl.bind(size=sub_lbl.setter('text_size'))
                card.add_widget(sub_lbl)
                
                self.key_input = TextInput(hint_text='Enter 15-Day Secret Key...', password=True, multiline=False, size_hint_y=None, height=dp(45), font_size=dp(14), background_color=(0.18, 0.20, 0.28, 1), foreground_color=(1, 1, 1, 1), hint_text_color=(0.5, 0.5, 0.6, 1))
                card.add_widget(self.key_input)
                
                self.hwid_lbl = Label(text=f"HWID: {self.my_hwid}\n(Tap to Copy)", font_size=dp(11), color=(0.4, 0.7, 1, 1), halign='center', size_hint_y=None, height=dp(35))
                card.add_widget(self.hwid_lbl)
                
                btn_row = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
                get_key_btn = Button(text='GET KEY', background_normal='', background_color=(0.25, 0.28, 0.36, 1), bold=True)
                get_key_btn.bind(on_press=self.copy_hwid)
                login_btn = Button(text='LOGIN', background_normal='', background_color=(0.1, 0.7, 0.35, 1), bold=True)
                login_btn.bind(on_press=self.verify_key)
                
                btn_row.add_widget(get_key_btn)
                btn_row.add_widget(login_btn)
                card.add_widget(btn_row)
                layout.add_widget(card)
                self.add_widget(layout)

            def copy_hwid(self, instance):
                Clipboard.copy(self.my_hwid)
                self.hwid_lbl.text = "✅ HWID Copied!"
                self.hwid_lbl.color = (0.2, 0.9, 0.4, 1)

            def verify_key(self, instance):
                if self.key_input.text.strip().upper() == generate_valid_key(self.my_hwid):
                    self.manager.current = 'dashboard'
                else:
                    self.hwid_lbl.text = "❌ Invalid ya Expired Key!"
                    self.hwid_lbl.color = (1, 0.3, 0.3, 1)

        class DashboardScreen(Screen):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.is_running = False
                
                layout = AnchorLayout(anchor_x='center', anchor_y='center')
                card = BoxLayout(orientation='vertical', padding=dp(25), spacing=dp(15), size_hint=(0.9, None))
                card.bind(minimum_height=card.setter('height'))

                with card.canvas.before:
                    Color(0.14, 0.16, 0.22, 1)
                    self.card_rect = RoundedRectangle(radius=[dp(15)])
                card.bind(size=lambda i, v: setattr(self.card_rect, 'size', v),
                          pos=lambda i, v: setattr(self.card_rect, 'pos', v))

                title_lbl = Label(text="E-Auto Dashboard", font_size=dp(20), bold=True, halign='left', size_hint_y=None, height=dp(35))
                title_lbl.bind(size=title_lbl.setter('text_size'))
                card.add_widget(title_lbl)

                status_box = BoxLayout(orientation='vertical', padding=dp(10), size_hint_y=None, height=dp(60))
                with status_box.canvas.before:
                    Color(0.10, 0.12, 0.17, 1)
                    self.status_rect = RoundedRectangle(radius=[dp(10)])
                status_box.bind(size=lambda i, v: setattr(self.status_rect, 'size', v),
                                pos=lambda i, v: setattr(self.status_rect, 'pos', v))
                
                self.status_title = Label(text="STATUS: IDLE", font_size=dp(11), color=(0.4, 0.8, 1, 1), bold=True, halign='left', size_hint_y=None, height=dp(20))
                self.status_title.bind(size=self.status_title.setter('text_size'))
                self.status_label = Label(text="● Ready to start process.", font_size=dp(12), halign='left', valign='middle')
                self.status_label.bind(size=self.status_label.setter('text_size'))
                status_box.add_widget(self.status_title)
                status_box.add_widget(self.status_label)
                card.add_widget(status_box)

                self.username_input = TextInput(hint_text='eKavach Username', multiline=False, size_hint_y=None, height=dp(45), font_size=dp(14), background_color=(0.18, 0.20, 0.28, 1), foreground_color=(1, 1, 1, 1))
                card.add_widget(self.username_input)
                
                self.password_input = TextInput(hint_text='eKavach Password', password=True, multiline=False, size_hint_y=None, height=dp(45), font_size=dp(14), background_color=(0.18, 0.20, 0.28, 1), foreground_color=(1, 1, 1, 1))
                card.add_widget(self.password_input)

                btn_row = BoxLayout(size_hint_y=None, height=dp(45), spacing=dp(10))
                self.run_btn = Button(text='▶ RUN', background_normal='', background_color=(0.1, 0.75, 0.35, 1), bold=True)
                self.run_btn.bind(on_press=self.start_screening)
                self.stop_btn = Button(text='⏹ STOP', background_normal='', background_color=(0.85, 0.2, 0.2, 1), bold=True)
                self.stop_btn.bind(on_press=self.stop_screening)
                
                btn_row.add_widget(self.run_btn)
                btn_row.add_widget(self.stop_btn)
                card.add_widget(btn_row)

                layout.add_widget(card)
                self.add_widget(layout)

            def update_status(self, text):
                Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', text))

            def start_screening(self, instance):
                if not self.is_running:
                    u = self.username_input.text.strip()
                    p = self.password_input.text.strip()
                    if not u or not p:
                        self.update_status("⚠️ Username/Password bharein!")
                        return
                    self.is_running = True
                    self.update_status("🔄 Connecting...")
                    threading.Thread(target=self.run_task, args=(u, p), daemon=True).start()

            def stop_screening(self, instance):
                self.is_running = False
                self.update_status("🛑 Stopped.")

            def run_task(self, u, p):
                session = requests.Session()
                try:
                    k_res = session.get(KEY_IV_URL, timeout=15)
                    if k_res.status_code == 200:
                        kd = k_res.json()
                        ak = kd.get("loginEncryptionKey") or kd.get("key")
                        iv = kd.get("initVector") or kd.get("iv")
                    else:
                        self.update_status(f"❌ Key Error ({k_res.status_code})")
                        self.is_running = False
                        return
                        
                    eu = encrypt_data(u, ak, iv)
                    ep = encrypt_data(p, ak, iv)
                    
                    login_payload = {"grant_type": "password", "username": eu, "password": ep, "client_id": "imtecho-ui", "client_secret": "imtecho-ui-secret"}
                    l_res = session.post(LOGIN_URL, data=login_payload, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15)
                    
                    if l_res.status_code == 200:
                        token = l_res.json().get("access_token")
                        session.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
                        self.update_status("✅ Login Success! Running bot...")
                    else:
                        self.update_status(f"❌ Login Fail ({l_res.status_code})")
                        self.is_running = False
                        return
                        
                    offset, limit, total_screened = 0, 50, 0
                    while self.is_running:
                        list_url = f"{BASE_URL}/api/ncd/members?limit={limit}&offset={offset}&roleName=FHW"
                        list_res = session.get(list_url, timeout=15)
                        
                        if list_res.status_code == 200:
                            pts = list_res.json()
                            if not pts: 
                                self.update_status(f"🎉 Complete! Total done: {total_screened}")
                                break
                            
                            for pt in pts:
                                if not self.is_running: break
                                m_id = str(pt.get('id'))
                                if not m_id: continue
                                
                                ts = int(time.time() * 1000)
                                hi = "Modhi(Kunaithi)"
                                
                                # A. Personal History
                                hist_p = {"memberId": m_id, "healthInfrastructure": hi, "height": str(random.randint(155, 175)), "weight": str(random.randint(55, 80)), "screeningStatus": "NO_ABNORMALITY", "createdOn": ts}
                                session.post(SAVE_URL, json=hist_p)
                                time.sleep(0.2)
                                
                                # B. Hypertension
                                is_bp_ref = random.randint(1, 100) <= 12
                                sys_bp = random.randint(140, 190) if is_bp_ref else random.randint(110, 130)
                                dia_bp = random.randint(90, 110) if is_bp_ref else random.randint(70, 80)
                                hyp_p = {"memberId": m_id, "healthInfrastructure": hi, "diseaseCode": "H", "systolicBP": str(sys_bp), "diastolicBP": str(dia_bp), "heartRate": str(random.randint(72, 98)), "screeningStatus": "Suspected" if is_bp_ref else "No Abnormality Detected", "wouldYouLikeToRefer": is_bp_ref, "referredTo": "Primary Health Centre" if is_bp_ref else "", "createdOn": ts}
                                session.post(SAVE_URL, json=hyp_p)
                                time.sleep(0.2)
                                
                                # C. Diabetes
                                is_sug_ref = (not is_bp_ref) and (random.randint(1, 100) <= 12)
                                sug_v = random.randint(165, 240) if is_sug_ref else random.randint(80, 120)
                                diab_p = {"memberId": m_id, "healthInfrastructure": hi, "diseaseCode": "D", "bloodSugar": str(sug_v), "screeningStatus": "Suspected" if is_sug_ref else "No Abnormality Detected", "wouldYouLikeToRefer": is_sug_ref, "referredTo": "Primary Health Centre" if is_sug_ref else "", "createdOn": ts}
                                session.post(SAVE_URL, json=diab_p)
                                time.sleep(0.2)
                                
                                # D. COPD
                                copd_p = {"memberId": m_id, "healthInfrastructure": hi, "diseaseCode": "C", "cough": False, "dyspnoeaSeverity": "Dyspnoea only with strenuous exercise", "screeningStatus": "NO_ABNORMALITY", "createdOn": ts}
                                session.post(SAVE_URL, json=copd_p)
                                
                                total_screened += 1
                                self.update_status(f"⚡ Saving {m_id} (Total: {total_screened})")
                                time.sleep(0.3)
                                
                            if len(pts) < limit: break
                            offset += limit
                            time.sleep(0.5)
                        else:
                            self.update_status(f"❌ Fetch Error ({list_res.status_code})")
                            break
                except Exception as e:
                    self.update_status(f"❌ Err: {str(e)[:25]}")
                self.is_running = False

        sm = ScreenManager()
        sm.add_widget(LockScreen(name='lock'))
        sm.add_widget(DashboardScreen(name='dashboard'))
        self.sv.clear_widgets()
        self.sv.add_widget(sm)

if __name__ == '__main__':
    SafeBootApp().run()
