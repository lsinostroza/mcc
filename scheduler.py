import logging
from flask_apscheduler import APScheduler
from datetime import datetime
from utils.mcc_config import get_mcc_accounts
from services.mcc_autenticator_services import MCCAuthService
from services.mcc_documentosxfacturarMCC_services import MCCDocumentosxFacturarService 
from dotenv import load_dotenv
import subprocess

load_dotenv()
logger = logging.getLogger("MCC-JOB")

scheduler = APScheduler()


# def lanzar_mcc_cuenta(cuenta):
#     subprocess.Popen(
#         ["python", "run_mcc_cuenta.py", cuenta],
#         stdout=None,
#         stderr=None
#     )


def job_documentos_x_facturar_mcc(app):

    with app.app_context():
        inicio = datetime.now()
        logger.info(f"[MCC-JOB] INICIO JOB MCC ")
        
        try:
            
            resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC()

            logger.info(
                "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                resultado,
                datetime.now() - inicio
            )

        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución MCC")
