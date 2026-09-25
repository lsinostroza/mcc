from config.conn import get_connection
from extendido.db import db
import json
from dotenv import load_dotenv
from utils.logger import configurar_logger
import uuid
from services.mcc_numeroReferencia_services import MCCOrderService
from services.authenticator_services import MCCAuthenticator

load_dotenv()

logger = configurar_logger()

class DocumentosPorFacturar:
    
    @staticmethod
    def documentos_por_facturarHana(cuenta_mcc, idcliente):

        #Consultar a Hana documento x facturar por sucursal
        conn = None
        cursor= None

        try:

            conn = get_connection()
            cursor = conn.cursor()

            #Sucursal a filtrar
            if cuenta_mcc == "ENEA":
                sql_sucursal = " "  
            if cuenta_mcc == "TEMUCO":
                sql_sucursal = "and t2.\"OcrCode\" = '002' "
            if cuenta_mcc == "ANTOFA":
                sql_sucursal = "and t2.\"OcrCode\" = '003' "
            if cuenta_mcc == "COPIAPO":
                sql_sucursal = "and t2.\"OcrCode\" = '004' "                                    

            query = """
                    SELECT distinct T0."FolioGUIA", T0."OrdenVenta", T0."Fecha", T0."Entidad", T0."RUT"
                    , T1."U_EtapaTransporte" as "TransporteInforma"
                    , T1."U_FechaEntregaTransporte" as "FechaEntregaTransporte"
                    , cast(T1."U_UrlImgTransporte" as varchar) as "URL_ImgTransporte"
                    , t2."OcrCode" as "Sucursal" 
                    FROM "CLPRDMAKITA"."MCL_vDocsxFactMCC" T0 
                    LEFT JOIN "CLPRDMAKITA"."ODLN" T1 ON T0."FolioGUIA" = T1."FolioNum"
                    LEFT JOIN "CLPRDMAKITA"."DLN1" T2 ON t2."DocEntry" = t1."DocEntry"
                    Where t0."Fecha" between ADD_DAYS(NEXT_DAY(LAST_DAY(current_date)), -26) and current_date 
                    and ifnull(cast(T1."U_UrlImgTransporte" as varchar),'')=''  
                    """ + sql_sucursal + """
                    Order by 2 
                """

            cursor.execute(query)
            rows = cursor.fetchall()

            documentos = []

            for folio_guia, orden_venta, fecha, entidad, rut, transporte_informa, fecha_entrega_transporte, url_img_transporte, sucursal in rows:
                if folio_guia is None or str(folio_guia).strip() == "":
                    continue

                #llenamos el arreglo
                documentos.append({
                    "FolioGUIA": str(folio_guia).strip(),
                    "OrdenVenta": str(orden_venta).strip() if orden_venta is not None else None,
                    "Fecha": fecha,
                    "Entidad": str(entidad).strip() if entidad is not None else None,
                    "RUT": str(rut).strip() if rut is not None else None,
                    "TransporteInforma": transporte_informa,
                    "FechaEntregaTransporte": fecha_entrega_transporte,
                    "URL_ImgTransporte": url_img_transporte,
                    "Sucursal": sucursal
                })


            logger.info(f"Consultar documentos por facturar en HANA")

            return documentos


        except Exception as e:
            logger.error(f"[MCC_HANA] Error al consultar HANA: {str(e)}", exc_info=True)
            raise Exception(f"Error al consultar HANA: {str(e)}")

        finally:
            try:
                if cursor:
                        cursor.close()
            except Exception:
                    pass

            try:
                if conn:
                    conn.close()
            except Exception:
                pass


    @staticmethod
    def consultar_endpoint_porfolio(cuenta_mcc, idcliente):

        documentos = DocumentosPorFacturar.documentos_por_facturarHana(cuenta_mcc, idcliente)

        id_ejecucion = str(uuid.uuid4())
        total_hana = len(documentos)
        procesados = 0
        errores = []
        detalle = []

        if not documentos:
            logger.info(f"No Existen registros en HANA para procesar endpoint MCC")
            return{
                "ok": False,
                "id_ejecucion": None,
                "total_hana": 0,
                "procesados": 0,
                "errores": ["No se encontraron documentos pendientes en HANA"],
                "detalle": []
            }
        else:
            logger.info(f"Registros a consultar: {total_hana}")

        logger.info(f"[MCC] Inicializando Autenticacion MCC {cuenta_mcc} para proceso de documentos por facturar")

        #Consultar token de Acceso
        token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)

        if not token:
            logger.error(f"[MCC] No se pudo autenticar cuenta MCC {cuenta_mcc}")
            return None


        for idx, row in enumerate(documentos, start=1):

            try:
                folio_guia = row.get("FolioGUIA") #or row.get("FOLIOGUIA") 

                if folio_guia is None:
                    raise ValueError("La fila HANA no contiene FolioGUIA")

                folio_guia = str(folio_guia).strip()

                if not folio_guia:
                    raise ValueError("FolioGUIA viene vacío")

                #llamada al endpoint
                DocumentosPorFacturar.consultar_folio_mcc(folio_guia, cuenta_mcc, idcliente)

                logger.info(f"[MCC] Consultando registro: {idx} en MCC para FolioGUIA={folio_guia} con la cuenta {cuenta_mcc}")
                
                continue


            except Exception as e:
                logger.error(f"[MCC_HANA] Error al consultar HANA: {str(e)}", exc_info=True)
                raise Exception(f"Error al consultar HANA: {str(e)}")
        
        logger.info(f"Acá va el return con el OK o False de la ejecución / Finalizado ")
        #return folio_guia
      

    @staticmethod
    def consultar_folio_mcc(folio_guia, cuenta_mcc, idcliente):

        log_detalle=None
        procesados = 0
        errores = []
        detalle = []

        #Consultar Servicio MCC
        respuesta_mcc, status_code = MCCOrderService.get_documentosDTE(folio_guia, cuenta_mcc, idcliente)
        logger.info(f"Respuesta_mcc: {respuesta_mcc}")


        #log_detalle.StatusConsultaMCC = status_code
        
        #log_detalle.RespuestaMCCJson = (
        MCCOrderService._serializar_json_seguro(respuesta_mcc)
        # )

        if status_code != 200:
            log_detalle.AccionBD = "error_consulta_mcc"
            log_detalle.ErrorProceso = (
                f"Error consultando MCC para FolioGUIA={folio_guia} (status={status_code})"
            )
        
            db.session.commit()
        
            errores.append(log_detalle.ErrorProceso)
            detalle.append({
                "folio_guia": folio_guia,
                "accion": "error_consulta_mcc",
                "status_code": status_code
            })
    
        

        # 3) Ejecutar insert/update/omitido
        resultado_insert = MCCOrderService.save_json_to_sql(respuesta_mcc, folio_guia)
        #logger.info(f"Resultado Insert: {resultado_insert}")


    

            
             
        






