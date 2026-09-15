import os
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv

from extendido.db import db
from models.tokens_model import APIToken  # Importar aquí para evitar problemas de importación circular
from utils.logger import configurar_logger

load_dotenv()  

logger = configurar_logger()


class MCCAuthenticator:

    @staticmethod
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

    @staticmethod
    def get_mcc_access_token(cuenta_mcc):
        """
        Obtiene el token de acceso para la cuenta MCC correspondiente.
        """
        cred = MCCAuthenticator.get_mcc_credentials(cuenta_mcc)

        if not cred:
            logger.error(f"Cuenta MCC no configurada o inválida: {cuenta_mcc}")
            return None

        # Verificar si el token está en la base de datos y no ha expirado
        token_record = (
            db.session.query(APIToken)
            .filter_by(client_id=cred["client_id"])
            .order_by(APIToken.id.desc())
            .first()
        )

        if token_record and token_record.expires_at > datetime.utcnow() + timedelta(minutes=2):
            return token_record.access_token

        return MCCAuthenticator.refresh_access_token(cuenta_mcc)

    @staticmethod
    def refresh_access_token(cuenta_mcc):
        """
        Autentica contra MCC usando Basic Auth y el payload de la cuenta indicada.
        """
        cred = MCCAuthenticator.get_mcc_credentials(cuenta_mcc)
        
        if not cred:
            logger.error(f"Cuenta MCC no configurada: {cuenta_mcc}")
            return None

        auth_url = "http://www.masterchilecargo.cl/apirest/"

        # 1. Dependiendo de cómo lo tengas configurado en Postman:
        # Opción A: Si Postman usa client_id y client_secret como Basic Auth:
        basic_auth = (os.getenv("MCC_CLIENT_ID"), os.getenv("MCC_CLIENT_SECRET"))
        
        # Y en el payload solo van los datos de usuario de la sucursal:
        payload = {
            "grant_type": "password",  # Si Postman requiere grant_type, añádelo aquí
            "username": cred["username"],
            "password": cred["password"],
            "client_id": cred["client_id"],
            "client_secret": cred["client_secret"],
            # Si Postman requiere grant_type, añádelo aquí (ej: "grant_type": "password")
        }

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }


        try:
            response = requests.post(
                auth_url, 
                data=payload, 
                auth=basic_auth, 
                headers=headers, 
                timeout=30
            )

            logger.info(f"[DEBUG-MCC] Status Code recibido: {response.status_code}")
            response.raise_for_status()
            
            # 1. Obtenemos el JSON general
            response_json = response.json()
            
            # 2. Extraemos el objeto interno 'data' donde realmente viene el token
            token_data = response_json.get("data", {})
            access_token = token_data.get("access_token")
            expires_in = token_data.get("expires_in", 3600)  # en segundos

            if access_token:
                expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))
                
                new_token = APIToken(
                    client_id=cred["client_id"],
                    access_token=access_token,
                    expires_at=expires_at,
                )

                db.session.add(new_token)
                db.session.commit()
                logger.info(f"[MCC-JOB] Token obtenido y guardado con éxito para {cuenta_mcc}")
                return access_token

            else:
                logger.error(f"Respuesta de MCC sin access_token: {response_json}")
                return None

        except requests.RequestException as e:
            logger.error(f"Error de red o HTTP al autenticar contra MCC: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Detalle del error del servidor: {e.response.text}")
            return None
        
        except Exception as e:
            logger.error(f"Error inesperado al guardar el token en base de datos: {e}")
            db.session.rollback()
            return None


