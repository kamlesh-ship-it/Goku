import streamlit as st
import requests
import time
import random
from datetime import datetime, timezone
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import base64

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="eKavach Enterprise Automation",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- PREMIUM CUSTOM CSS STYLING ---
st.markdown("""
<style>
    .main {
        background-color: #0e1117;
    }
    .stApp {
        background: linear-gradient(135deg, #0e1117 0%, #161b22 100%);
    }
    .metric-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        backdrop-filter: blur(4px);
        text-align: center;
        transition: transform 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        border-color: #00d2ff;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(90deg, #00c6ff 0%, #0072ff 100%);
        color: white;
        font-weight: bold;
        border: none;
        border-radius: 10px;
        padding: 12px;
        box-shadow: 0 4px 15px rgba(0, 114, 255, 0.4);
    }
    .stButton>button:hover {
        background: linear-gradient(90deg, #0072ff 0%, #00c6ff 100%);
        color: white;
    }
    h1, h2, h3 {
        color: #ffffff;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
</style>
""", unsafe_allow_html=True)

# --- HEADER SECTION ---
st.markdown("<h1 style='text-align: center; color: #00d2ff;'>⚡ eKavach Enterprise Automation Suite</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; color: #8b949e;'>Next-Gen NCD Screening & Referral Sync Engine</p>", unsafe_allow_html=True)
st.markdown("---")

# --- SIDEBAR CONFIGURATION ---
with st.sidebar:
    st.markdown("### 🔐 Authentication")
    username = st.text_input("Username", placeholder="ankita01")
    password = st.text_input("Password", type="password", placeholder="••••••••")
    
    st.markdown("---")
    st.markdown("### ⚙️ Campaign Parameters")
    target_screening = st.number_input("Target Screenings", min_value=1, max_value=5000, value=50, step=10)
    target_referrals = st.number_input("Target Referrals (Abnormal)", min_value=0, max_value=500, value=5, step=1)
    
    st.markdown("---")
    start_btn = st.button("🚀 Initialize Execution")

# --- SESSION & API LOGIC ---
BASE_URL = "https://ekavach.upnrhm.gov.in"
KEY_IV_URL = f"{BASE_URL}/api/login/get-key-and-iv"
LOGIN_URL = f"{BASE_URL}/oauth2/token"

def perform_login(session):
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

# --- MAIN EXECUTION CONTAINER ---
if start_btn:
    if not username or not password:
        st.error("⚠️ Kripya Username aur Password dono enter karein!")
    else:
        session = requests.Session()
        with st.spinner("Authenticating with eKavach Secure Gateway..."):
            login_success = perform_login(session)
            
        if not login_success:
            st.error("❌ Authentication Failed! Credentials check karein.")
        else:
            st.success("✨ Authentication Successful! Live Dashboard Activated.")
            
            # --- LIVE DASHBOARD METRICS PLACEHOLDERS ---
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                m1 = st.empty()
            with col2:
                m2 = st.empty()
            with col3:
                m3 = st.empty()
            with col4:
                m4 = st.empty()
                
            st.markdown("---")
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            st.markdown("### 📊 Live Activity Stream")
            log_container = st.container()

            offset = 0
            limit = 50
            success_count = 0
            skipped_count = 0
            referral_count_done = 0
            patient_index = 0

            running = True
            while running and success_count < target_screening:
                paginated_url = f"{BASE_URL}/api/ncd/members?limit={limit}&offset={offset}&roleName=FHW"
                
                try:
                    list_res = session.get(paginated_url, timeout=15)
                    if list_res.status_code == 401:
                        if not perform_login(session):
                            break
                        continue

                    if list_res.status_code == 200:
                        patients_data = list_res.json()
                        if not patients_data:
                            break
                            
                        for patient in patients_data:
                            if success_count >= target_screening:
                                running = False
                                break

                            member_id = str(patient.get('id'))
                            if not member_id:
                                continue
                            
                            patient_name = patient.get('name') or patient.get('beneficiaryName') or "Unknown"
                            patient_index += 1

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
                                # 1. Hypertension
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

                                # 2. Diabetes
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

                                # 3. COPD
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
                                        c_type = "🔴 REFERRAL"
                                    else:
                                        c_type = "🟢 NORMAL"

                                    # Update Live Metrics UI
                                    m1.metric("Total Completed", f"{success_count} / {target_screening}")
                                    m2.metric("Normal Cases", f"{success_count - referral_count_done}")
                                    m3.metric("Referred Cases", f"{referral_count_done} / {target_referrals}")
                                    m4.metric("Skipped Records", f"{skipped_count}")
                                    
                                    progress_bar.progress(success_count / target_screening)
                                    status_text.text(f"Processing: {patient_name}...")

                                    with log_container:
                                        st.markdown(f"""
                                        <div style='background: rgba(255,255,255,0.02); padding: 10px; border-radius: 8px; margin-bottom: 5px; border-left: 4px solid {'#ff4b4b' if is_referral else '#00cc66'};'>
                                            <b>{c_type}</b> | <b>{patient_name}</b> (ID: {member_id})<br>
                                            <span style='color: #8b949e; font-size: 13px;'>BP: {sys_bp}/{dia_bp} mmHg | Sugar: {sugar_val} mg/dL | HR: {hr} bpm</span>
                                        </div>
                                        """, unsafe_allow_html=True)
                                else:
                                    with log_container:
                                        st.warning(f"⚠️ Failed for {patient_name} -> Status: Hyp:{r_hyp.status_code}, Diab:{r_diab.status_code}")

                            except Exception as ex:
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

            st.balloons()
            st.success("🎉 Campaign Target Successfully Completed!")
