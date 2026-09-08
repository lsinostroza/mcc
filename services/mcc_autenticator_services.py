import requests
import logging
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from extendido.db import db
from models.tokens_model import APIToken

load_dotenv()
logger = logging.getLogger(__name__)

class MCCAuthService:

    @staticmethod
    def revoke_mcc_token():
        """
        MCC NO soporta múltiples tokens activos por client_id.
        Antes de autenticar otra cuenta, se debe invalidar el contexto previo.
        """
        APIToken.query.delete()
        db.session.commit()
        logger.info("Contexto MCC limpiado (tokens revocados).")


    @staticmethod
    def get_valid_token():
        """
        Retorna token válido si existe; si no, autentica explícitamente
        la cuenta solicitada.
        """
        token_record = (
            APIToken.query
            .filter_by(client_id=os.getenv("MCC_CLIENT_ID")
                       )
            .order_by(APIToken.id.desc())
            .first()
        )

        # if not token_record:
        #     logger.info(f"No se encontró token MCC en DB, autenticando...")
        #     return MCCAuthService.refresh_access_token()


        if token_record and token_record.expires_at > datetime.utcnow() + timedelta(minutes=2):
            return token_record.access_token

        return MCCAuthService.refresh_access_token()


    @staticmethod
    def refresh_access_token():
        """
        Autentica contra MCC usando las credenciales de la cuenta indicada.
        """
        # match cuenta_mcc:
            # case "ENEA":
            #     cred = {
            #         "username": os.getenv("MCC_USERNAME"),
            #         "password": os.getenv("MCC_PASSWORD"),
            #         "client_secret": os.getenv("MCC_CLIENT_SECRET"),
            #     }
            # case "TEMUCO":
            #     cred = {
            #         "username": os.getenv("TCO_USERNAME"),
            #         "password": os.getenv("TCO_PASSWORD"),
            #         "client_secret": os.getenv("TCO_CLIENT_SECRET"),
            #     }
            # case "ANTOFA":
            #     cred = {
            #         "username": os.getenv("ANF_USERNAME"),
            #         "password": os.getenv("ANF_PASSWORD"),
            #         "client_secret": os.getenv("ANF_CLIENT_SECRET"),
            #     }
            # case "COPIAPO":
            #     cred = {
            #         "username": os.getenv("CPO_USERNAME"),
            #         "password": os.getenv("CPO_PASSWORD"),
            #         "client_secret": os.getenv("CPO_CLIENT_SECRET"),
            #     }
            # case _:
            #     logger.error(f"Cuenta MCC no configurada: {cuenta_mcc}")
            #     return None



        # if not all(cred.values()):
        #     logger.error(f"Credenciales incompletas para cuenta MCC: {cuenta_mcc}")
        #     return None

        #cred = cuentas.get(cuenta_mcc)
    
        # if not cred:
        #     logger.error(f"Cuenta MCC no configurada: {cuenta_mcc}")
        #     return None

      
        url = "http://www.masterchilecargo.cl/apirest/"

        payload = {
            "grant_type": "password",
            "username": os.getenv("ANF_USERNAME"), #cred["username"],
            "password": os.getenv("ANF_PASSWORD"), #cred["password"],
            "client_id": os.getenv("MCC_CLIENT_ID"),
            "client_secret": os.getenv("ANF_CLIENT_SECRET") #cred["client_secret"],
        }

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }

        try:
            response = requests.post(url, data=payload, headers=headers, timeout=10)

            if response.status_code != 200:
                logger.error(f"MCC Auth Error {response.status_code}: {response.text}")
                return None

            json_response = response.json()

            if "data" not in json_response or "access_token" not in json_response["data"]:
                logger.error(f"Respuesta MCC inválida: {json_response}")
                return None

            token_data = json_response["data"]
            expires_in = int(token_data.get("expires_in", 3600))

            new_token = APIToken(
                client_id=os.getenv("MCC_CLIENT_ID"),
                access_token=token_data["access_token"],
                refresh_token=token_data.get("refresh_token"),
                expires_at=datetime.utcnow() + timedelta(seconds=expires_in),
            )

            db.session.add(new_token)
            db.session.commit()

            logger.info(f"Token MCC generado correctamente para cuenta ")

            return new_token.access_token

        except Exception:
            logger.exception("Excepción autenticando con MCC")
            return None
        



