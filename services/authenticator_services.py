#autentificar usuarios de MCC para obtener token de acceso
#los usuarios utilizan credenciales de la cuenta MCC correspondiente (ENEA, TEMUCO, ANTOFA, COPIAPO)
#la autenticacion se realiza mediante un POST a la URL de MCC con los datos de las credenciales

from venv import logger

import requests
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from utils.logger import configurar_logger
from models.tokens_model import APIToken  # Importar aquí para evitar problemas de importación circular
from extendido.db import db

load_dotenv()   

logger = configurar_logger()

def get_mcc_credentials(cuenta_mcc):
    """
    Devuelve las credenciales de la cuenta MCC correspondiente.
    """
    cuentas = {
        "ENEA": {
            "username": os.getenv("MCC_USERNAME"),
            "password": os.getenv("MCC_PASSWORD"),
            "client_id": os.getenv("MCC_CLIENT_ID"),
            "client_secret": os.getenv("MCC_CLIENT_SECRET"),
        },
        "TEMUCO": {
            "username": os.getenv("TCO_USERNAME"),
            "password": os.getenv("TCO_PASSWORD"),
            "client_id": os.getenv("TCO_CLIENT_ID"),
            "client_secret": os.getenv("TCO_CLIENT_SECRET"),
        },
        "ANTOFA": {
            "username": os.getenv("ANF_USERNAME"),
            "password": os.getenv("ANF_PASSWORD"),
            "client_id": os.getenv("ANF_CLIENT_ID"),
            "client_secret": os.getenv("ANF_CLIENT_SECRET"),
        },
        "COPIAPO": {
            "username": os.getenv("CPO_USERNAME"),
            "password": os.getenv("CPO_PASSWORD"),
            "client_id": os.getenv("CPO_CLIENT_ID"),
            "client_secret": os.getenv("CPO_CLIENT_SECRET"),
        },
    }

    return cuentas.get(cuenta_mcc)


def get_mcc_access_token(cuenta_mcc):
    """
    Obtiene el token de acceso para la cuenta MCC correspondiente.
    """
    cred = get_mcc_credentials(cuenta_mcc)
    if not cred:
        logger.error(f"Cuenta MCC no configurada: {cuenta_mcc}")
        return None

    # Verificar si el token está en la base de datos y no ha expirado

    token_record = (
        db.query(APIToken)
        .filter_by(client_id=cred["client_id"])
        .order_by(APIToken.id.desc())
        .first()
    )

    if token_record and token_record.expires_at > datetime.utcnow() + timedelta(minutes=2):
        return token_record.access_token

    return refresh_access_token(cuenta_mcc)


def refresh_access_token(cuenta_mcc):
    """
    Autentica contra MCC usando las credenciales de la cuenta indicada.
    """
    cred = get_mcc_credentials(cuenta_mcc)
    if not cred:
        logger.error(f"Cuenta MCC no configurada: {cuenta_mcc}")
        return None

    # Realizar la autenticación contra MCC
    auth_url = "http://www.masterchilecargo.cl/apirest/"

    payload = {
        "username": cred["username"],
        "password": cred["password"],
        "client_id": cred["client_id"],
        "client_secret": cred["client_secret"],
    }

    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
    }


    try:
        response = requests.post(auth_url, json=payload, headers=headers, timeout=30)

        response.raise_for_status()
        data = response.json()
        access_token = data.get("access_token")
        expires_in = data.get("expires_in",3600)  # en segundos

        if access_token and expires_in:
            expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
            # Guardar el token en la base de datos
            new_token = APIToken(
                client_id=cred["client_id"],
                access_token=access_token,
                expires_at=expires_at,
            )

            db.add(new_token)
            db.commit()
            return access_token

        else:
            logger.error(f"Respuesta inválida de MCC: {data}")
            return None

    except requests.RequestException as e:
        logger.error(f"Error al autenticar contra MCC: {e}")
        return None