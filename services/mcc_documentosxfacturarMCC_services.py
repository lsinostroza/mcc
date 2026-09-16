import json
import uuid
from extendido.db import db
from config.conn import get_connection
from services.mcc_enviarCorreo_services import EnvioCorreoMCC
from utils.logger import configurar_logger
from models.mcc_documentosxfacturarMCC_model import ProcesoGuiaDetalle
from services.mcc_numeroReferencia_services import MCCOrderService

logger = configurar_logger()


class MCCDocumentosxFacturarService:

    @staticmethod
    def _obtener_documentos_pendientes_hana(cuenta_mcc):
        conn = None
        cursor = None

        try:
            conn = get_connection()
            cursor = conn.cursor()

            # Sucursal a filtrar
            if cuenta_mcc == "ENEA":
                sql_sucursal = " "  
            if cuenta_mcc == "TEMUCO":
                sql_sucursal = "and t2.\"OcrCode\" = '002' "
            if cuenta_mcc == "ANTOFA":
                sql_sucursal = "and t2.\"OcrCode\" = '003' "
            if cuenta_mcc == "COPIAPO":
                sql_sucursal = "and t2.\"OcrCode\" = '004' "                                    

            query = """
                    SELECT distinct T0."OrdenVenta", T0."Fecha", T0."Entidad", T0."RUT", T0."FolioGUIA"
					, T1."U_EtapaTransporte" as "TransporteInforma"
					, T1."U_FechaEntregaTransporte" as "FechaEntregaTransporte"
					, cast(T1."U_UrlImgTransporte" as varchar) as "URL_ImgTransporte"
                    , t2."OcrCode" as "Sucursal" 
                    FROM "CLPRDMAKITA"."MCL_vDocsxFactMCC" T0 
                    LEFT JOIN "CLPRDMAKITA"."ODLN" T1 ON T0."FolioGUIA" = T1."FolioNum"
                    LEFT JOIN "CLPRDMAKITA"."DLN1" T2 ON t2."DocEntry" = t1."DocEntry"
                    Where t0."Fecha" between ADD_MONTHS(NEXT_DAY(LAST_DAY(current_date)), -2) and current_date 
                    and ifnull(T1."U_EtapaTransporte",'')='' 
                    """ + sql_sucursal + """    
                    or T1."U_EtapaTransporte" <> 'Entrega Completa' 
                    Order by 5 

                    """

            cursor.execute(query)
            rows = cursor.fetchall()

            documentos = []

            for orden_venta, fecha, entidad, rut, folio_guia, transporte_informa, fecha_entrega_transporte, url_img_transporte, sucursal in rows:
                if folio_guia is None or str(folio_guia).strip() == "":
                    continue

                documentos.append({
                    "OrdenVenta": str(orden_venta).strip() if orden_venta is not None else None,
                    "Fecha": fecha,
                    "Entidad": str(entidad).strip() if entidad is not None else None,
                    "RUT": str(rut).strip() if rut is not None else None,
                    "FolioGUIA": str(folio_guia).strip(),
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
    def _serializar_json_seguro(data):
        try:
            return json.dumps(data, ensure_ascii=False, default=str)
        except Exception:
            return str(data)

    @staticmethod
    def _resolver_accion_bd(resultado_insert):
        """
        Determina la acción principal del save_json_to_sql
        """
        if not resultado_insert:
            return "error_proceso"

        if resultado_insert.get("insertados", 0) > 0:
            return "insertado"

        if resultado_insert.get("actualizados", 0) > 0:
            return "actualizado"

        if resultado_insert.get("omitidos", 0) > 0:
            return "omitido"

        if resultado_insert.get("ok") is False:
            return "error_proceso"

        return "sin_accion"
    

    @staticmethod
    def get_documentosxfacturarMCC(cuenta_mcc: str):

        """
            Proceso principal:
            1. Consulta HANA documentos pendientes por facturar
            2. Obtiene FolioGUIA
            3. Consulta MCC
            4. Ejecuta save_json_to_sql (insert/update/omitido)
            5. Guarda detalle por guía en mcc_procesoGuiasDetalle
        """

        # from services.mcc_autenticator_services import MCCAuthService
        from services.authenticator_services import MCCAuthenticator

        logger.info(f"[MCC] Inicializando Autenticacion MCC {cuenta_mcc} para proceso de documentos por facturar")

        # MCCAuthService.revoke_mcc_token()

        token = MCCAuthenticator.get_mcc_access_token(cuenta_mcc)

        if not token:
            logger.error(f"[MCC] No se pudo autenticar cuenta MCC {cuenta_mcc}")

            return None
        

        try:

            documentos = MCCDocumentosxFacturarService._obtener_documentos_pendientes_hana(cuenta_mcc)

            if not documentos:
                logger.warning(f"[MCC_HANA] No se encontraron documentos pendientes en HANA para la cuenta {cuenta_mcc}")
                return {
                    "ok": False,
                    "id_ejecucion": None,
                    "total_hana": 0,
                    "procesados": 0,
                    "errores": ["No se encontraron documentos pendientes en HANA"],
                    "detalle": []
                }

            id_ejecucion = str(uuid.uuid4())
            total_hana = len(documentos)
            procesados = 0
            errores = []
            detalle = []

            for idx, row in enumerate(documentos, start=1):
                log_detalle = None

                try:
                    folio_guia = row.get("FolioGUIA") #or row.get("FOLIOGUIA") 

                    if folio_guia is None:
                        raise ValueError("La fila HANA no contiene FolioGUIA")

                    folio_guia = str(folio_guia).strip()

                    if not folio_guia:
                        raise ValueError("FolioGUIA viene vacío")

                    orden_venta = row.get("OrdenVenta") #or row.get("ORDENVENTA") 
                    fecha_hana = row.get("Fecha") #or row.get("FECHA")
                    entidad = row.get("Entidad") #or row.get("ENTIDAD")
                    rut = row.get("RUT") #or row.get("Rut")
                    transporte_informa = row.get("TransporteInforma")
                    fecha_entrega_transporte = row.get("FechaEntregaTransporte")
                    url_img_transporte = row.get("URL_ImgTransporte")


                    # 1) Guardar snapshot de HANA
                    log_detalle = ProcesoGuiaDetalle(
                        IdEjecucion=id_ejecucion,
                        FolioGuia=folio_guia,
                        OrdenVenta=orden_venta,
                        FechaHana=fecha_hana,
                        Entidad=str(entidad) if entidad is not None else None,
                        Rut=str(rut) if rut is not None else None,
                        TransporteInforma=transporte_informa,
                        FechaEntregaTransporte=fecha_entrega_transporte,
                        URL_ImgTransporte=url_img_transporte,
                        RespuestaHanaJson=MCCDocumentosxFacturarService._serializar_json_seguro(row)
                    )

                    db.session.add(log_detalle)
                    db.session.commit()

                    logger.info(f"[MCC] Consultando registro: {idx} en MCC para FolioGUIA={folio_guia} con la cuenta {cuenta_mcc}")

                    # 2) Consultar MCC
                    respuesta_mcc, status_code = MCCOrderService.get_documentosDTE(folio_guia)


                    log_detalle.StatusConsultaMCC = status_code
                    log_detalle.RespuestaMCCJson = (
                        MCCDocumentosxFacturarService._serializar_json_seguro(respuesta_mcc)
                    )

                    if status_code != 200:
                        log_detalle.AccionBD = "error_consulta_mcc"
                        log_detalle.ErrorProceso = (
                            f"Error consultando MCC para FolioGUIA={folio_guia} (status={status_code})"
                        )
                        db.session.commit()

                        errores.append(log_detalle.ErrorProceso)
                        detalle.append({
                            "indice": idx,
                            "folio_guia": folio_guia,
                            "accion": "error_consulta_mcc",
                            "status_code": status_code
                        })
                        continue

                    # 3) Ejecutar insert/update/omitido
                    resultado_insert = MCCOrderService.save_json_to_sql(respuesta_mcc)

                    log_detalle.ResultadoBDJson = (
                        MCCDocumentosxFacturarService._serializar_json_seguro(resultado_insert)
                    )
                    log_detalle.AccionBD = MCCDocumentosxFacturarService._resolver_accion_bd(resultado_insert)

                    if not resultado_insert.get("ok", False):
                        log_detalle.ErrorProceso = MCCDocumentosxFacturarService._serializar_json_seguro(
                            resultado_insert.get("errores", [])
                        )

                    db.session.commit()

                    detalle.append({
                        "indice": idx,
                        "folio_guia": folio_guia,
                        "accion": log_detalle.AccionBD,
                        "resultado_insert": resultado_insert
                    })

                    procesados += 1

                except Exception as e:
                    logger.error(
                        f"[MCC_HANA] Error procesando fila HANA: {str(e)}",
                        exc_info=True
                    )

                    errores.append(str(e))

                    try:
                        if log_detalle:
                            log_detalle.AccionBD = "error_proceso"
                            log_detalle.ErrorProceso = str(e)
                            db.session.commit()
                    except Exception:
                        db.session.rollback()

                    detalle.append({
                        "indice": idx,
                        "row": row,
                        "accion": "error_proceso",
                        "error": str(e)
                    })

            logger.info(
                f"[MCC_HANA] Proceso finalizado con la cuenta {cuenta_mcc}. IdEjecucion={id_ejecucion} | Total en HANA={total_hana} | Procesados={procesados} | Errores={len(errores)}"
                
            )

            
            cuenta = cuenta_mcc if cuenta_mcc else "desconocida"    
            EnvioCorreoMCC.enviarCorreoFinalizaMCC(
                nombre_cuenta=cuenta,
                id_ejecucion=id_ejecucion,
                total_hana=total_hana,
                procesados=procesados,
                errores=errores
            )
            
            logger.info(f"[MCC_HANA] Email de notificación enviado para IdEjecucion={id_ejecucion} | Cuenta={cuenta} ")

            return {
                "ok": True,
                "id_ejecucion": id_ejecucion,
                "total_hana": total_hana,
                "procesados": procesados,
                "errores": errores,
                "detalle": detalle
            }
        
            

        except Exception as e:
            logger.error(
                f"[MCC_HANA] Error fatal en get_documentosxfacturarMCC: {str(e)}",
                exc_info=True
            )
            return {
                "ok": False,
                "id_ejecucion": None,
                "total_hana": 0,
                "procesados": 0,
                "errores": [str(e)],
                "detalle": []
            }



    @staticmethod
    def get_detalle_ejecucion(id_ejecucion: str):
        """
        Retorna todo el detalle guardado para una ejecución.
        """
        try:
            registros = (
                ProcesoGuiaDetalle.query
                .filter(ProcesoGuiaDetalle.IdEjecucion == id_ejecucion)
                .order_by(ProcesoGuiaDetalle.Id.asc())
                .all()
            )

            if not registros:
                return {
                    "ok": False,
                    "error": f"No se encontraron registros para IdEjecucion={id_ejecucion}"
                }, 404

            data = []
            for r in registros:
                data.append({
                    "id": r.Id,
                    "id_ejecucion": r.IdEjecucion,
                    "folio_guia": r.FolioGuia,
                    "orden_venta": r.OrdenVenta,
                    "fecha_hana": r.FechaHana,
                    "entidad": r.Entidad,
                    "rut": r.Rut,
                    "status_consulta_mcc": r.StatusConsultaMCC,
                    "accion_bd": r.AccionBD,
                    "error_proceso": r.ErrorProceso,
                    "fecha_proceso": r.FechaProceso.isoformat() if r.FechaProceso else None,
                    "respuesta_hana_json": r.RespuestaHanaJson,
                    "respuesta_mcc_json": r.RespuestaMCCJson,
                    "resultado_bd_json": r.ResultadoBDJson
                })

            return {
                "ok": True,
                "id_ejecucion": id_ejecucion,
                "total": len(data),
                "data": data
            }, 200

        except Exception as e:
            logger.error(
                f"[MCC_HANA] Error al consultar detalle de ejecución: {str(e)}",
                exc_info=True
            )
            return {
                "ok": False,
                "error": str(e)
            }, 500



from datetime import datetime, date

@staticmethod
def _parse_hana_datetime(value):
    """
    Convierte el valor de fecha obtenido desde HANA a datetime real.
    Soporta datetime, date y string en varios formatos.
    """
    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())

    value = str(value).strip()
    if not value:
        return None

    formatos = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
    ]

    for fmt in formatos:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    raise ValueError(f"No se pudo convertir FechaHana a datetime: {value}")

