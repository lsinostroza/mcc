import os
import requests
from requests import Session
from dotenv import load_dotenv

load_dotenv()

SL_BASE = os.getenv('SL_BASE')
SL_USER = os.getenv('SL_USER')
SL_PASS = os.getenv('SL_PASS')

def get_sl_session() -> Session:
    sess = requests.Session()
    if not SL_USER or not SL_PASS:
        raise RuntimeError('Service Layer credentials not set')
    auth_url = f"{SL_BASE}/Login"
    payload = {"UserName": SL_USER, "Password": SL_PASS}
    try:
        resp = sess.post(auth_url, json=payload, verify=False)
        resp.raise_for_status()
    except Exception as e:
        raise RuntimeError(f"Service Layer login failed. SL_BASE={SL_BASE}. Error: {str(e)}")
    return sess
