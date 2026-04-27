import sys
from flask import Flask
from services.mcc_documentosxfacturarMCC_services import (
    MCCDocumentosxFacturarService
)
from services.mcc_autenticator_services import MCCAuthService
from utils.logger import configurar_logger

logger = configurar_logger()

def main(cuenta_mcc):
    app = Flask(__name__)

    with app.app_context():
        logger.info(f"[MCC-RUNNER] INICIO | Cuenta={cuenta_mcc}")

        MCCAuthService.revoke_mcc_token()

        token = MCCAuthService.get_valid_token(cuenta_mcc)
        if not token:
            raise Exception(f"No se pudo autenticar cuenta MCC {cuenta_mcc}")

        MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

        logger.info(f"[MCC-RUNNER] FIN | Cuenta={cuenta_mcc}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python run_mcc_cuenta.py <CUENTA_MCC>")

    main(sys.argv[1])
