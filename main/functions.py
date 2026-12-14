import os
from dotenv import load_dotenv
import requests
import random
import platform
import subprocess
import barcode
from barcode.writer import ImageWriter

load_dotenv()

def send_sms(phone, msg):
    url = os.environ.get('SMS_SENDER_BASE_URL')
    url += 'send_sms/'
    data = {
        'phone': phone,
        'msg': msg
    }
    r = requests.post(
        url=url,
        data=data
    )
    return r.status_code

def send_sms_several(data):
    url = os.environ.get('SMS_SENDER_BASE_URL')
    url += 'send_several_sms/'
    r = requests.post(
        url = url,
        json = data
    )
    return r.status_code

def generate_barcode(prefix: str = "860") -> str:
    """
    Product uchun EAN-13 formatidagi bar code raqamini generatsiya qiladi.

    prefix: davlat kodi (860 = O'zbekiston). Qolgan raqamlar tasodifiy,
            oxirgi raqam esa nazorat summasi (check digit) sifatida hisoblanadi.
    """
    if not prefix.isdigit() or len(prefix) >= 12:
        raise ValueError("prefix faqat raqamlardan iborat va 12 belgidan qisqa bo'lishi kerak")

    # 12 ta raqamga to'ldiramiz
    body = prefix + "".join(str(random.randint(0, 9)) for _ in range(12 - len(prefix)))

    # EAN-13 nazorat raqamini hisoblash
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(body))
    check_digit = (10 - total % 10) % 10

    return body + str(check_digit)

def number_to_month(n):
    match n:
        case 1: return "Yanvar"
        case 2: return "Fevral"
        case 3: return "Mart"
        case 4: return "Aprel"
        case 5: return "May"
        case 6: return "Iyun"
        case 7: return "Iyul"
        case 8: return "Avgust"
        case 9: return "Sentyabr"
        case 10: return "Oktyabr"
        case 11: return "Noyabr"
        case 12: return "Dekabr"