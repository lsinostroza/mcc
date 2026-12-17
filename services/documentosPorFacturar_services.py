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
        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()

            sql_sucursal = " "  
            if cuenta_mcc == "TEMUCO":
                sql_sucursal = "and t2.\"OcrCode\" = '002' "
            elif cuenta_mcc == "ANTOFA":
                sql_sucursal = "and t2.\"OcrCode\" = '003' "
            elif cuenta_mcc == "COPIAPO":
                sql_sucursal = "and t2.\"OcrCode\" = '004' "                                    

            # query = """
            #         SELECT distinct T0."FolioGUIA", T0."OrdenVenta", T0."Fecha", T0."Entidad", T0."RUT"
            #         , T1."U_EtapaTransporte" as "TransporteInforma"
            #         , T1."U_FechaEntregaTransporte" as "FechaEntregaTransporte"
            #         , cast(T1."U_UrlImgTransporte" as varchar) as "URL_ImgTransporte"
            #         , t2."OcrCode" as "Sucursal" 
            #         FROM "CLPRDMAKITA"."MCL_vDocsxFactMCC" T0 
            #         LEFT JOIN "CLPRDMAKITA"."ODLN" T1 ON T0."FolioGUIA" = T1."FolioNum"
            #         LEFT JOIN "CLPRDMAKITA"."DLN1" T2 ON t2."DocEntry" = t1."DocEntry"
            #         Where t0."Fecha" between ADD_DAYS(NEXT_DAY(LAST_DAY(current_date)), -45) and current_date 
            #         """ + sql_sucursal + """
            #         Order by 3,1 
            #     """

            query = """
                    Select distinct t0."FolioNum" as "FolioGUIA", t4."DocNum" as "OrdenVenta", t0."DocDate" as "Fecha"
                    , t0."CardCode" as "Entidad", t2."LicTradNum" as "RUT"
                    , T0."U_EtapaTransporte" as "TransporteInforma"
                    , T0."U_FechaEntregaTransporte" as "FechaEntregaTransporte"
                    , cast(T0."U_UrlImgTransporte" as varchar) as "URL_ImgTransporte"
                    , t1."OcrCode" as "Sucursal"
                    From "CLPRDMAKITA"."ODLN" T0
                    INNER JOIN "CLPRDMAKITA"."DLN1" T1 on t1."DocEntry" = t0."DocEntry"
                    LEFT JOIN "CLPRDMAKITA"."OCRD" t2 on t2."CardCode" = t0."CardCode"
                    LEFT JOIN "CLPRDMAKITA"."RDR1" t3 on t3."DocEntry" = t1."BaseEntry"
                    LEFT JOIN "CLPRDMAKITA"."ORDR" t4 on t4."DocEntry" = t3."DocEntry"
                    LEFT JOIN "CLPRDMAKITA"."INV1" t5 on t5."BaseEntry" = t1."DocEntry"
                    LEFT JOIN "CLPRDMAKITA"."OINV" t6 on t6."DocEntry" = t5."DocEntry"
                    Where t0."CANCELED" = 'N'
                    and t4."U_TipoDoc" = 'VENTAS' and t0."CardCode" <> 'C1000-6' 
                    and t0."DocDate" between ADD_DAYS(NEXT_DAY(LAST_DAY(current_date)), -50) and current_date 
                    and ifnull(T0."FolioNum",0) <> 0
   					and ifnull(cast(T0."U_UrlImgTransporte" as varchar),'')='' 
                    Order by 3,1 
                    """

            cursor.execute(query)
            rows = cursor.fetchall()

            documentos = []
            for folio_guia, orden_venta, fecha, entidad, rut, transporte_informa, fecha_entrega_transporte, url_img_transporte, sucursal in rows:
                if folio_guia is None or str(folio_guia).strip() == "":
                    continue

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

            return documentos

        except Exception as e:
            logger.error(f"[MCC_HANA] Error al consultar HANA: {str(e)}", exc_info=True)
            raise Exception(f"Error al consultar HANA: {str(e)}")

        finally:
            if cursor:
                try: cursor.close()
                except: pass
            if conn:
                try: conn.close()
                except: pass


    @staticmethod
    def consultar_endpoint_porfolio(cuenta_mcc, idcliente):
        documentos = DocumentosPorFacturar.documentos_por_facturarHana(cuenta_mcc, idcliente)

        id_ejecucion = str(uuid.uuid4())
        total_hana = len(documentos)
        procesados = 0
        errores_proceso = []
        detalle_proceso = []

        if not documentos:
            logger.info(f"No Existen registros en HANA para procesar endpoint MCC")
            return {
                "ok": False,
                "id_ejecucion": id_ejecucion,
                "total_hana": 0,
                "procesados": 0,
                "errores": ["No se encontraron documentos pendientes en HANA"],
                "detalle": []
            }

        logger.info(f"Registros a consultar: {total_hana}")
        logger.info(f"[MCC] Inicializando Autenticacion MCC {cuenta_mcc} para proceso de documentos por facturar")

        token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)
        if not token:
            logger.error(f"[MCC] No se pudo autenticar cuenta MCC {cuenta_mcc}")
            return {
                "ok": False,
                "id_ejecucion": id_ejecucion,
                "total_hana": total_hana,
                "procesados": 0,
                "errores": [f"No se pudo autenticar cuenta MCC {cuenta_mcc}"],
                "detalle": []
            }

        for idx, row in enumerate(documentos, start=1):
            folio_guia = row.get("FolioGUIA")
            try:
                if not folio_guia:
                    raise ValueError("La fila HANA no contiene FolioGUIA válido")

                logger.info(f"[MCC] Consultando registro: {idx}/{total_hana} en MCC para FolioGUIA={folio_guia}")
                
                # Llamada unitaria controlada
                resultado = DocumentosPorFacturar.consultar_folio_mcc(folio_guia, cuenta_mcc, idcliente)
                procesados += 1
                detalle_proceso.append({
                    "folio_guia": folio_guia,
                    "resultado": resultado
                })

            except Exception as e:
                error_msg = f"Error procesando FolioGUIA={folio_guia}: {str(e)}"
                logger.error(f"[MCC_HANA] {error_msg}", exc_info=True)
                errores_proceso.append(error_msg)

        return {
            "ok": len(errores_proceso) == 0,
            "id_ejecucion": id_ejecucion,
            "total_hana": total_hana,
            "procesados": procesados,
            "errores": errores_proceso,
            "detalle": detalle_proceso
        }
      

    @staticmethod
    def consultar_folio_mcc(folio_guia, cuenta_mcc, idcliente):
        # 1) Consultar Servicio MCC
        respuesta_mcc, status_code = MCCOrderService.get_documentosDTE(folio_guia, cuenta_mcc, idcliente)

        if status_code != 200:
            error_msj = f"Error consultando MCC para FolioGUIA={folio_guia} (status={status_code})"
            logger.error(error_msj)
            return {"ok": False, "error": error_msj, "status_code": status_code}

        # 2) Ejecutar insert/update en SQL Server y propagar a HANA
        respuesta_proceso = MCCOrderService.save_json_to_sql(respuesta_mcc, folio_guia)
        logger.info(f"Proceso Finalizado para Folio {folio_guia}: {respuesta_proceso}")
        return respuesta_proceso


