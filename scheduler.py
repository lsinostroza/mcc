import logging
from flask_apscheduler import APScheduler
from extendido.db import db
from datetime import datetime
from services.mcc_documentosxfacturarMCC_services import MCCDocumentosxFacturarService 
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("MCC-JOB")

scheduler = APScheduler()

def job_documentos_x_facturar_mcc(app):

    with app.app_context():
        inicio = datetime.now()
     
        try:
            
            logger.info(f"[MCC-JOB] INICIO JOB MCC ")       
            
            resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC()

            logger.info(
                "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                resultado,
                datetime.now() - inicio
            )

        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución MCC")

        finally:
            db.session.remove()
