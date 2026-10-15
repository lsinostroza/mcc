import logging
from datetime import datetime
from flask_apscheduler import APScheduler
from dotenv import load_dotenv
from pathlib import Path
from extendido.db import db
from services import mcc_numeroReferencia_services
from services.authenticator_services import MCCAuthenticator
#from services.mcc_documentosxfacturarMCC_services import MCCDocumentosxFacturarService 
from services.documentosPorFacturar_services import DocumentosPorFacturar 
from services.cediblesRetiraBirumen_services import cargar_imagenes_desde_directorio
from services.actualizaDocumentoBirumen_services import actualizar_documentos_retirosBirumen

import os


load_dotenv()
logger = logging.getLogger("MCC-JOB")

scheduler = APScheduler()

def job_cuenta_enea(app):
    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "ENEA"
        idcliente = os.getenv("MCC_CLIENT_ID")

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC ENEA")
            access_token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)
            #access_token = "ok"

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")

                #Se inicia el proceso de captura de documentos
                #resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc, idcliente)
                resultado = DocumentosPorFacturar.consultar_endpoint_porfolio(cuenta_mcc, idcliente)


                logger.info(
                    "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                    resultado,
                    datetime.now() - inicio
                )

            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove() 


def job_cuenta_anf(app):
    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "ANTOFA"
        idcliente = os.getenv("ANF_CLIENT_ID")

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC ANF")
            access_token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")
                #resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc, idcliente)
                resultado = DocumentosPorFacturar.consultar_endpoint_porfolio(cuenta_mcc, idcliente)

                logger.info(
                    "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                    resultado,
                    datetime.now() - inicio
                )
            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove() 


def job_cuenta_tem(app):
    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "TEMUCO"
        idcliente = os.getenv("TCO_CLIENT_ID")

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC TEMUCO")
            access_token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")
                #resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc)
                resultado = DocumentosPorFacturar.consultar_endpoint_porfolio(cuenta_mcc, idcliente)

                logger.info(
                    "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                    resultado,
                    datetime.now() - inicio
                )
            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove()


def job_cuenta_cpo(app):
    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "COPIAPO"
        idcliente = os.getenv("CPO_CLIENT_ID")

        try:
            logger.info(f"[MCC-JOB] INICIO JOB MCC COPIAPO")
            access_token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)

            if access_token:
                logger.info(f"[MCC-JOB] Token válido para la cuenta MCC {cuenta_mcc}. Ejecutando job...")
                #resultado = MCCDocumentosxFacturarService.get_documentosxfacturarMCC(cuenta_mcc, idcliente)
                resultado = DocumentosPorFacturar.consultar_endpoint_porfolio(cuenta_mcc, idcliente)
                
                logger.info(
                    "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                    resultado,
                    datetime.now() - inicio
                )
            else:
                logger.error(f"[MCC-JOB] Token inválido o no disponible para la cuenta MCC {cuenta_mcc}. No se ejecutará el job.")
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove()



def job_carga_cedibles_birumen(app):
    with app.app_context():
        inicio = datetime.now()

        try:
            logger.info(f"[MCC-JOB] INICIO JOB CARGAS CEDIBLES BIRUMEN")
            # Ruta UNC (ajusta si es necesario)
            RAIZ = Path(r"\\birumen\Cedibles\guias")

            resultado = cargar_imagenes_desde_directorio(RAIZ)

            logger.info(
                    "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",
                    resultado,
                    datetime.now() - inicio
                )
            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB carga cedibles birumen") 

        finally:
            db.session.remove()


def job_actualiza_retiros_birumen(app):
    with app.app_context():
        inicio = datetime.now()
        cuenta_mcc = "ENEA"
        idcliente = "BIRUMEN"

        try:
            # logger.info(f"[MCC-JOB] INICIO JOB MCC ENEA")
            # access_token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)
            #access_token = "ok"

            logger.info(f"[MCL-JOB] Actualiza Retiros MCL ")
            actualizar_documentos_retirosBirumen.obtener_folios_birumen()


            # logger.info(
            #     "[MCC-JOB] Fin ejecución job MCC | duración=%s | ok=%s",  resultado,
            #     datetime.now() - inicio
            # )

            
        except Exception:
            logger.exception(f"[MCC-JOB] Error ejecución JOB MCC {cuenta_mcc}") 

        finally:
            db.session.remove() 
