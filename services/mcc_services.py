import requests
from utils.logger import configurar_logger
from services.mcc_autenticator_services import MCCAuthService

logger = configurar_logger()

class MCCOrderService:

    @staticmethod
    def get_order(order_number):
        token = MCCAuthService.get_valid_token()

        if not token:
            return {"error": "No se pudo obtener token válido"}, 401

        url = f"http://www.masterchilecargo.cl/apirest/index.php/opedido_mcc/{order_number}"
        headers = {"Authorization": f"Bearer {token}"}

        logger.info(f"[MCC] Solicitud de orden: {url}")

        response = requests.get(url, headers=headers)
        return response.json(), response.status_code    