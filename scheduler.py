import logging
import token
from flask_apscheduler import APScheduler
from extendido.db import db
from datetime import datetime
# from services.mcc_documentosxfacturarMCC_services import MCCDocumentosxFacturarService 
from services.authenticator_services import get_mcc_access_token
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("MCC-JOB")

scheduler = APScheduler()


#llamada autenticacion por cuenta MCC
#quiero probar el acceso de cada cuenta MCC y ver si el token es válido, si no lo es, loguear error y no ejecutar el job

def job_cuenta_anf(app):

    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "ANTOFA"  # Cambia esto según la cuenta que quieras usar

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC ANF")

            # Verificar si el token es válido
            access_token = get_mcc_access_token(cuenta_mcc)

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")
                # Aquí puedes llamar a la función que realiza el trabajo específico para la cuenta MCC
                # resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)
                # logger.info(
                #     "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                #     resultado,
                #     datetime.now() - inicio
                # )
            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove() 


    
def job_cuenta_tem(app):

    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "TEMUCO"  # Cambia esto según la cuenta que quieras usar

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC TEMUCO")

            # Verificar si el token es válido
            access_token = get_mcc_access_token(cuenta_mcc)

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")
                # Aquí puedes llamar a la función que realiza el trabajo específico para la cuenta MCC
                # resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)
                # logger.info(
                #     "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                #     resultado,
                #     datetime.now() - inicio
                # )
            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove()


def job_cuenta_cpo(app):

    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "COPIAPO"  # Cambia esto según la cuenta que quieras usar

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC COPIAPO")

            # Verificar si el token es válido
            access_token = get_mcc_access_token(cuenta_mcc)

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")
                # Aquí puedes llamar a la función que realiza el trabajo específico para la cuenta MCC
                # resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)
                # logger.info(
                #     "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                #     resultado,
                #     datetime.now() - inicio
                # )
            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove()



# def job_documentos_x_facturar_mcc(app):

#     with app.app_context():
#         inicio = datetime.now()
#         cuenta_mcc = "ENEA"  # Cambia esto según la cuenta que quieras usar
     
#         try:
            
#             logger.info(f"[MCC-JOB] INICIO JOB MCC ")       
            
#             resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

#             logger.info(
#                 "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
#                 resultado,
#                 datetime.now() - inicio
#             )

#         except Exception:
#             logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")
#         finally:
#             db.session.remove()



# def job_documentos_x_facturar_mccanf(app):

#     with app.app_context():
#         inicio = datetime.now()
#         cuenta_mcc = "ANTOFA"  # Cambia esto según la cuenta que quieras usar
    
#         try:
            
#             logger.info(f"[MCC-JOB] INICIO JOB MCC ANF")       
            
#             resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

#             logger.info(
#                 "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
#                 resultado,
#                 datetime.now() - inicio
#             )

#         except Exception:
#             logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")

#         finally:
#             db.session.remove()


# def job_documentos_x_facturar_mcctem(app):

#     with app.app_context():
#         inicio = datetime.now()
#         cuenta_mcc = "TEMUCO"  # Cambia esto según la cuenta que quieras usar
    
#         try:
            
#             logger.info(f"[MCC-JOB] INICIO JOB MCC TEMUCO")       
            
#             resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

#             logger.info(
#                 "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
#                 resultado,
#                 datetime.now() - inicio
#             )

#         except Exception:
#             logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")

#         finally:
#             db.session.remove()


# def job_documentos_x_facturar_mcccpo(app):

#     with app.app_context():
#         inicio = datetime.now()
#         cuenta_mcc = "COPIAPO"  # Cambia esto según la cuenta que quieras usar
    
#         try:
            
#             logger.info(f"[MCC-JOB] INICIO JOB MCC COPIAPO")       
            
#             resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)

#             logger.info(
#                 "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
#                 resultado,
#                 datetime.now() - inicio
#             )

#         except Exception:
#             logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}")

#         finally:
#             db.session.remove()

