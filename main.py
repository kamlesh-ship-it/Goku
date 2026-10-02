from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.clock import Clock
import threading
import requests
import time
import random
from datetime import datetime, timezone
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import base64

class EKavachApp(App):
    def build(self):
        self.title = "eKavach Pro Automation"
        self.running_flag = False
        
        root = BoxLayout(orientation='vertical', padding=12, spacing=8)
        
        # Header Title
        root.add_widget(Label(text="[b]eKavach NCD Automation Suite[/b]", markup=True, font_size=18, size_hint_y=None, height=35))
        
        # Form Grid
        form_layout = GridLayout(cols=2, spacing=8, size_hint_y=None, height=190)
        
        form_layout.add_widget(Label(text="Username:", halign="left"))
        self.username_input = TextInput(text="", hint_text="Apna Username dalein", multiline=False, size_hint_y=None, height=40)
        form_layout.add_widget(self.username_input)
        
        form_layout.add_widget(Label(text="Password:", halign="left"))
        self.password_input = TextInput(text="", hint_text="Password dalein", password=True, multiline=False, size_hint_y=None, height=40)
        form_layout.add_widget(self.password_input)
        
        form_layout.add_widget(Label(text="Target Screenings:", halign="left"))
        self.target_input = TextInput(text="50", multiline=False, size_hint_y=None, height=40)
        form_layout.add_widget(self.target_input)
        
        form_layout.add_widget(Label(text="Target Referrals:", halign="left"))
        self.ref_input = TextInput(text="5", multiline=False, size_hint_y=None, height=40)
        form_layout.add_widget(self.ref_input)
        
        root.add_widget(form_layout)
        
        # Action Buttons Layout (Start & Stop)
        btn_layout = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=45)
        
        self.start_btn = Button(text="Start Automation", background_color=(0, 0.6, 1, 1))
        self.start_btn.bind(on_press=self.start_automation)
        btn_layout.add_widget(self.start_btn)
        
        self.stop_btn = Button(text="Stop", background_color=(1, 0.2, 0.2, 1), disabled=True)
        self.stop_btn.bind(on_press=self.stop_automation)
        btn_layout.add_widget(self.stop_btn)
        
        root.add_widget(btn_layout)
        
        # Live Logs Console
        root.add_widget(Label(text="[b]Live Activity Logs:[/b]", markup=True, size_hint_y=None, height=25))
        
        scroll = ScrollView(size_hint=(1, 1))
        self.log_label = Label(text="System ready. Enter credentials and click Start.\n", size_hint_y=None, text_size=(340, None), halign="left", valign="top")
        self.log_label.bind(texture_size=self.update_text_size)
        scroll.add_widget(self.log_label)
        root.add_widget(scroll)
        
        return root

    def update_text_size(self, instance, value):
        instance.text_size = (value[0], None)
        instance.height = max(value[1], 200)

    def log(self, message):
        Clock.schedule_once(lambda dt: self.append_log(message))

    def append_log(self, message):
        self.log_label.text += message + "\n"

    def start_automation(self, instance):
        username = self.username_input.text.strip()
        password = self.password_input.text.strip()
        
        if not username or not password:
            self.log("[ERROR] Kripya Username aur Password dono enter karein!")
            return
            
        try:
            target_screening = int(self.target_input.text.strip())
            target_referrals = int(self.ref_input.text.strip())
        except ValueError:
            self.log("[ERROR] Target aur Referrals mein sahi number dalein!")
            return

        self.running_flag = True
        self.start_btn.disabled = True
        self.stop_btn.disabled = False
        self.log_label.text = "" # Clear previous logs
        
        threading.Thread(target=self.run_bot, args=(username, password, target_screening, target_referrals)).start()

    def stop_automation(self, instance):
        self.running_flag = False
        self.log("\n[STOPPED] User ne process rok diya hai.")
        self.start_btn.disabled = False
        self.stop_btn.disabled = True

    def run_bot(self, username, password, target_screening, target_referrals):
        self.log("[INFO] Connecting and authenticating with eKavach...")
        session = requests.Session()
        BASE_URL = "https://ekavach.upnrhm.gov.in"
        KEY_IV_URL = f"{BASE_URL}/api/login/get-key-and-iv"
        LOGIN_URL = f"{BASE_URL}/oauth2/token"

        def perform_login():
            try:
                key_res = session.get(KEY_IV_URL, timeout=10)
                if key_res.status_code == 200:
                    key_data = key_res.json()
                    aes_key = key_data.get("loginEncryptionKey") or key_data.get("key")
                    init_vector = key_data.get("initVector") or key_data.get("iv")
                else:
                    return False
            except Exception:
                return False

            def encrypt_data(plain_text, key, iv):
                cipher = AES.new(key.encode('utf-8'), AES.MODE_CBC, iv.encode('utf-8'))
                padded = pad(plain_text.encode('utf-8'), AES.block_size)
                return base64.b64encode(cipher.encrypt(padded)).decode('utf-8')

            login_payload = {
                "grant_type": "password",
                "username": encrypt_data(username, aes_key, init_vector),
                "password": encrypt_data(password, aes_key, init_vector),
                "loginas": "",
                "client_id": "imtecho-ui",
                "client_secret": "imtecho-ui-secret"
            }

            login_res = session.post(LOGIN_URL, data=login_payload, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=10)

            if login_res.status_code == 200:
                access_token = login_res.json().get("access_token")
                session.headers.update({
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {access_token}"
                })
                return True
            return False

        if not perform_login():
            self.log("[ERROR] Login Failed! Credentials galat ho sakte hain.")
            self.start_btn.disabled = False
            self.stop_btn.disabled = True
            return

        self.log("[SUCCESS] Login successful! Searching patient records...")
        
        offset = 0
        limit = 50
        success_count = 0
        skipped_count = 0
        referral_count_done = 0

        while self.running_flag and success_count < target_screening:
            paginated_url = f"{BASE_URL}/api/ncd/members?limit={limit}&offset={offset}&roleName=FHW"
            try:
                self.log(f"[FETCHING] Batch offset {offset} se data laya ja raha hai...")
                list_res = session.get(paginated_url, timeout=15)
                
                if list_res.status_code == 401:
                    self.log("[AUTH] Token expire ho gaya, refreshing...")
                    if not perform_login():
                        break
                    continue

                if list_res.status_code == 200:
                    patients_data = list_res.json()
                    if not patients_data:
                        self.log("[DONE] Portal par aur records nahi bache.")
                        break
                        
                    for patient in patients_data:
                        if not self.running_flag or success_count >= target_screening:
                            break

                        member_id = str(patient.get('id'))
                        if not member_id:
                            continue
                        
                        patient_name = patient.get('name') or patient.get('beneficiaryName') or "Unknown"

                        if patient.get('hypertension') is not None and patient.get('diabetes') is not None:
                            skipped_count += 1
                            continue 

                        if patient.get('referredForHypertension') or patient.get('referredForDiabetes'):
                            skipped_count += 1
                            continue

                        remaining_needed = target_screening - success_count
                        remaining_refs = target_referrals - referral_count_done
                        is_referral = False
                        if remaining_refs > 0:
                            if random.random() < (remaining_refs / remaining_needed):
                                is_referral = True

                        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
                        
                        try:
                            hyp_get = session.get(f"{BASE_URL}/api/ncd/lastrecordforhypertension?doneByAnyRole=true&memberId={member_id}", timeout=10)
                            hyp_payload = hyp_get.json() if (hyp_get.status_code == 200 and hyp_get.text.strip()) else {"memberId": int(member_id), "diseaseCode": "H"}

                            if is_referral:
                                sys_bp, dia_bp, hr = str(random.randint(145, 175)), str(random.randint(95, 112)), str(random.randint(88, 105))
                                h_status, ref_flag, ref_to = "SUSPECTED", True, "Primary Health Centre"
                            else:
                                sys_bp, dia_bp, hr = str(random.randint(115, 125)), str(random.randint(75, 82)), str(random.randint(72, 84))
                                h_status, ref_flag, ref_to = "NO_ABNORMALITY", False, None

                            hyp_payload.update({
                                "systolicBP": sys_bp, "diastolicBP": dia_bp, "heartRate": hr,
                                "screeningStatus": h_status, "status": h_status, "state": "COMPLETED",
                                "screenCode": "END_SCREENING", "serviceDate": now_utc,
                                "wouldYouLikeToRefer": ref_flag, "referredTo": ref_to
                            })
                            r_hyp = session.post(f"{BASE_URL}/api/ncd/hypertension", json=hyp_payload, timeout=10)

                            diab_get = session.get(f"{BASE_URL}/api/ncd/lastrecordfordiabetes?doneByAnyRole=true&memberId={member_id}", timeout=10)
                            diab_payload = diab_get.json() if (diab_get.status_code == 200 and diab_get.text.strip()) else {"memberId": int(member_id), "diseaseCode": "D"}

                            if is_referral:
                                sugar_val, d_status = str(random.randint(160, 230)), "SUSPECTED"
                            else:
                                sugar_val, d_status = str(random.randint(95, 115)), "NO_ABNORMALITY"

                            diab_payload.update({
                                "bloodSugar": sugar_val, "screeningStatus": d_status, "status": d_status,
                                "state": "COMPLETED", "screenCode": "END_SCREENING", "serviceDate": now_utc,
                                "wouldYouLikeToRefer": ref_flag, "referredTo": ref_to
                            })
                            r_diab = session.post(f"{BASE_URL}/api/ncd/diabetes", json=diab_payload, timeout=10)

                            copd_payload = {
                                "cough": False, "dyspnoeaSeverity": "NO_DYSPNOEA", "diseaseCode": "C",
                                "memberId": int(member_id), "screenCode": "END_SCREENING",
                                "screeningStatus": "NO_ABNORMALITY", "state": "COMPLETED", "serviceDate": now_utc
                            }
                            r_copd = session.post(f"{BASE_URL}/api/ncd/copd", json=copd_payload, timeout=10)

                            if r_hyp.status_code in [200, 201] and r_diab.status_code in [200, 201] and r_copd.status_code in [200, 201]:
                                success_count += 1
                                if is_referral:
                                    referral_count_done += 1
                                    c_type = "REFERRAL"
                                else:
                                    c_type = "NORMAL"
                                self.log(f"[{c_type}] {patient_name} Saved! ({success_count}/{target_screening})")
                        except Exception:
                            pass
                        time.sleep(0.1)

                    if success_count >= target_screening:
                        break
                    if len(patients_data) < limit:
                        break
                    offset += limit
                else:
                    break
            except Exception:
                time.sleep(1)
                continue

        self.log(f"\n--- CAMPAIGN FINISHED ---\nSaved: {success_count} | Referrals: {referral_count_done}")
        self.start_btn.disabled = False
        self.stop_btn.disabled = True

if __name__ == '__main__':
    EKavachApp().run()
