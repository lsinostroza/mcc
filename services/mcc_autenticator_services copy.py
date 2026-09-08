from wsgiref import headers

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

    TOKEN_MARGIN_MINUTES = 2

    CONFIG = {
        "ENEA": {
            "username": os.getenv("MCC_USERNAME"),
            "password": os.getenv("MCC_PASSWORD"),
            "client_secret": os.getenv("MCC_CLIENT_SECRET"),
        },
        "TEMUCO": {
            "username": os.getenv("TCO_USERNAME"),
            "password": os.getenv("TCO_PASSWORD"),
            "client_secret": os.getenv("TCO_CLIENT_SECRET"),
        },
        "ANTOFA": {
            "username": os.getenv("ANF_USERNAME"),
            "password": os.getenv("ANF_PASSWORD"),
            "client_secret": os.getenv("ANF_CLIENT_SECRET"),
        },
        "COPIAPO": {
            "username": os.getenv("CPO_USERNAME"),
            "password": os.getenv("CPO_PASSWORD"),
            "client_secret": os.getenv("CPO_CLIENT_SECRET"),
        }
    }

    API_URL = "http://www.masterchilecargo.cl/apirest/"

    @staticmethod
    def revoke_mcc_token():
        """
        Elimina todos los tokens almacenados localmente.
        """
        try:
            APIToken.query.delete()
            db.session.commit()

            logger.info(
                "Todos los tokens MCC fueron eliminados "
                "del almacenamiento local."
            )

        except Exception:
            db.session.rollback()
            logger.exception(
                "Error eliminando tokens MCC."
            )

    @staticmethod
    def get_valid_token(cuenta_mcc: str):
        """
        Retorna un token válido desde BD.

        Si no existe o está expirado, genera uno nuevo
        utilizando la cuenta solicitada.
        """

        try:

            token_record = (
                APIToken.query
                .order_by(APIToken.id.desc())
                .first()
            )

            if (
                token_record and
                token_record.expires_at >
                datetime.utcnow() +
                timedelta(
                    minutes=MCCAuthService.TOKEN_MARGIN_MINUTES
                )
            ):
                logger.info(
                    f"Reutilizando token MCC vigente. "
                    f"Generado por cuenta "
                    f"{token_record.cuenta_mcc}"
                )

                return token_record.access_token

            logger.info(
                f"No existe token vigente. "
                f"Se generará uno nuevo usando "
                f"la cuenta {cuenta_mcc}"
            )

            return MCCAuthService.refresh_access_token(
                cuenta_mcc
            )

        except Exception:
            logger.exception(
                "Error obteniendo token MCC."
            )
            return None

    @staticmethod
    def refresh_access_token(cuenta_mcc: str):
        """
        Genera un nuevo token MCC.

        IMPORTANTE:
        MCC sólo permite un token activo por client_id.
        Por esta razón, antes de registrar el nuevo token
        se eliminan los anteriores.
        """

        try:

            cuenta_mcc = cuenta_mcc.strip().upper()

            cred = MCCAuthService.CONFIG.get(cuenta_mcc)

            if not cred:
                logger.error(
                    f"Cuenta MCC no configurada: "
                    f"{cuenta_mcc}"
                )
                return None

            if not all(cred.values()):
                logger.error(
                    f"Credenciales incompletas para "
                    f"la cuenta {cuenta_mcc}"
                )
                return None



            payload = {
                "grant_type": "password",
                "username": os.getenv("MCC_USERNAME"), #cred["username"].strip(),
                "password": os.getenv("MCC_PASSWORD"), #cred["password"].strip(),
                "client_id": os.getenv("MCC_CLIENT_ID").strip(),
                "client_secret": os.getenv("MCC_CLIENT_SECRET"), #cred["client_secret"].strip(),
            }

            headers = {
                "Content-Type":
                "application/x-www-form-urlencoded",
                "Accept": "application/json",
            }

            logger.info(
                f"Solicitando nuevo token MCC "
                f"para cuenta {cuenta_mcc}"
            )

            response = requests.post(
                MCCAuthService.API_URL,
                data=payload,
                headers=headers,
                timeout=15
            )

            if response.status_code != 200:

                logger.error(
                    f"MCC Auth Error "
                    f"{response.status_code}: "
                    f"{response.text}"
                )

                return None

            json_response = response.json()

            if (

                "access_token" not in json_response or
                "expires_in" not in json_response
            ):
                logger.error(
                    f"Respuesta inválida de MCC Auth: "
                    f"{json_response}"
                )
                return None

        except Exception:
            logger.exception(
                "Error generando token MCC."
            )
            return None

        # Eliminar tokens anteriores
        MCCAuthService.revoke_mcc_token()
