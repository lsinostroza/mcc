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
        cuenta_mcc = "ENEA"  # Cambia esto según la cuenta que quieras usar
     
        try:
            
            logger.info(f"[MCC-JOB] INICIO JOB MCC ")       
            
            resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

            logger.info(
                "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                resultado,
                datetime.now() - inicio
            )

        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")
        finally:
            db.session.remove()



def job_documentos_x_facturar_mccanf(app):

    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "ANTOFA"  # Cambia esto según la cuenta que quieras usar
    
        try:
            
            logger.info(f"[MCC-JOB] INICIO JOB MCC ANF")       
            
            resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

            logger.info(
                "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                resultado,
                datetime.now() - inicio
            )

        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")

        finally:
            db.session.remove()


def job_documentos_x_facturar_mcctem(app):

    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "TEMUCO"  # Cambia esto según la cuenta que quieras usar
    
        try:
            
            logger.info(f"[MCC-JOB] INICIO JOB MCC TEMUCO")       
            
            resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

            logger.info(
                "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                resultado,
                datetime.now() - inicio
            )

        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")

        finally:
            db.session.remove()


def job_documentos_x_facturar_mcccpo(app):

    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "COPIAPO"  # Cambia esto según la cuenta que quieras usar
    
        try:
            
            logger.info(f"[MCC-JOB] INICIO JOB MCC COPIAPO")       
            
            resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

            logger.info(
                "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                resultado,
                datetime.now() - inicio
            )

        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")

        finally:
            db.session.remove()

