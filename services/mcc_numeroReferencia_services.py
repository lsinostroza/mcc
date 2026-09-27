import os
import json
import re
import base64
import binascii
import requests
from decimal import Decimal, InvalidOperation
from datetime import datetime

from extendido.db import db
from models.tokens_model import APIToken
from services.mcc_autenticator_services import MCCAuthService
from models.numerosReferencias_model import NumeroReferencia
from utils.logger import configurar_logger

from config.conn import get_connection
from config.connSQL import get_connectionSQL

logger = configurar_logger()

class MCCOrderService:

    FIELD_MAP = {
        "Alto": "Alto",
        "Ancho": "Ancho",
        "Largo": "Largo",
        "Bultos": "Bultos",
        "Categoria": "CategoriaDespacho",
        "CodigoCliente": "CodigoCliente",
        "DocuCliente": "FolioDocumento",
        "Estado": "EstadoTransporte",
        "FechaDocEscaneado": "FechaDocEscaneado",
        "FechaEntrega": "FechaEntregaTransporte",
        "FechaFoto": "FechaFoto",
        "FechaOrden": "FechaOrden",
        "KPV": "KPV",
        "Kfinal": "Kfinal",
        "LocDestino": "LocalDestino",
        "NombreRecibe": "NombreRecibe",
        "NumeroOrden": "NumeroOrden",
        "Pallets": "Pallets",
        "Peso": "Peso",
        "RutRecibe": "RutRecibe",
        "Documento": "DocumentoImagen",
        "Docu_jpg": "FotoEntrega"
    }

    DECIMAL_FIELDS = {"Alto", "Ancho", "Largo", "KPV", "Kfinal", "Peso"}
    INT_FIELDS = {"Bultos", "Pallets", "FolioDocumento"}
    DATE_FIELDS = {
        "FechaDocEscaneado",
        "FechaEntregaTransporte",
        "FechaFoto",
        "FechaOrden"
    }

    MAX_BINARY_SIZE = 15 * 1024 * 1024  # 15 MB


    @staticmethod
    def get_documentosDTE(number_dte, cuenta_mcc, idcliente):
        """
        Este método ASUME que el contexto MCC ya está autenticado.
        NO intenta renovar token.
        """

        token_record = (
            APIToken.query
            .filter_by(client_id= idcliente) #MCC_CLIENT_ID
            .order_by(APIToken.id.desc())
            .first()
        )

        if not token_record:
            return {"error": "No existe contexto MCC autenticado"}, 401
        

        url = (
            f"http://www.masterchilecargo.cl/apirest/index.php/"
            f"referencia_mcc/{idcliente}/{number_dte}"
        )


        headers = {
            "Authorization": f"Bearer {token_record.access_token}",
            "Accept": "application/json"
        }

        response = requests.get(url, headers=headers, timeout=10)

        logger.info(
            f"[MCC] Consulta {url} FolioGUIA={number_dte} | "
            f"status_code={response.status_code}"
        )

        if response.status_code == 401:
            raise Exception("Sesión MCC inválida o expirada durante el proceso")

        return response.json(), response.status_code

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

    # MÉTODO AUXILIAR PARA EXTRAER O FILTRAR EL FOLIO CORRECTO
    @staticmethod
    def _extract_folio(raw_docu_cliente, target_folio=None):

        """
        Extrae y limpia el/los folios presentes en DocuCliente.
        Si se pasa target_folio, busca coincidencia exacta con él.
        """
        logger.info(f"Folio Buscado Extraido {target_folio}")

        if not raw_docu_cliente:
            return target_folio

        # Busca todas las secuencias numéricas (separadas por -, /, espacios, etc.)
        folios_encontrados = re.findall(r'\d+', str(raw_docu_cliente))
        logger.info(f"Folio Capturado Extraido {folios_encontrados}")

        if not folios_encontrados:
            return target_folio

        # Si especificamos el folio buscado y está dentro de la lista, lo retornamos
        if target_folio is not None:
            target_str = str(target_folio).strip()

            if target_str in folios_encontrados:
                return int(target_str)

        # Si no se pasó target_folio o no hizo match, retorna el primer folio numérico válido
        return int(folios_encontrados[0])


    # MÉTODOS DE PARSEO Y LIMPIEZA
    @staticmethod
    def _clean_empty(value):
        if value is None:
            return None
        if isinstance(value, str):
            value = value.strip()
            if value == "" or value.lower() == "none":
                return None
        return value

    @staticmethod
    def _parse_decimal(value, field_name):
        value = MCCOrderService._clean_empty(value)
        if value is None:
            return None

        try:
            value = str(value).replace(",", ".")
            return Decimal(value)

        except (InvalidOperation, ValueError):
            raise ValueError(f"Campo {field_name}: decimal inválido -> {value}")

    @staticmethod
    def _parse_int(value, field_name):
        value = MCCOrderService._clean_empty(value)

        if value is None:
            return None

        try:
            return int(str(value))

        except (TypeError, ValueError):

            raise ValueError(f"Campo {field_name}: entero inválido -> {value}")


    @staticmethod
    def _parse_datetime(value, field_name):

        value = MCCOrderService._clean_empty(value)

        if value is None:
            return None

        formatos = [
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f"
        ]

        for fmt in formatos:
            try:
                return datetime.strptime(str(value), fmt)
            except ValueError:
                continue

        raise ValueError(f"Campo {field_name}: fecha inválida -> {value}")

    @staticmethod
    def _parse_pdf_document(value):
        value = MCCOrderService._clean_empty(value)
        if value is None:
            return None

        raw_value = str(value).strip()
        if "base64," in raw_value:
            raw_value = raw_value.split("base64,", 1)[1]

        try:
            decoded = base64.b64decode(raw_value, validate=True)
            
            if len(decoded) > MCCOrderService.MAX_BINARY_SIZE:
                logger.warning("[MCC Parse] DocumentoPDF excede el tamaño máximo permitido. Se asigna None.")
                return None

            if not decoded.startswith(b"%PDF"):
                logger.warning("[MCC Parse] DocumentoPDF no tiene formato PDF válido (magic bytes). Se asigna None.")
                return None

            return decoded
        except (binascii.Error, ValueError, Exception) as e:
            logger.warning(f"[MCC Parse] Error al decodificar PDF Base64: {str(e)}. Se asigna None.")
            return None

    @staticmethod
    def _parse_jpg_image(value):
        value = MCCOrderService._clean_empty(value)
        if value is None:
            return None

        raw_value = str(value).strip()
        if "base64," in raw_value:
            raw_value = raw_value.split("base64,", 1)[1]

        try:
            decoded = base64.b64decode(raw_value, validate=True)

            if len(decoded) > MCCOrderService.MAX_BINARY_SIZE:
                logger.warning("[MCC Parse] FotoEntrega excede el tamaño máximo permitido. Se asigna None.")
                return None

            # Validar cabecera JPG (\xFF\xD8\xFF) o PNG (\x89PNG) por si la API envía otros formatos
            if not (decoded.startswith(b"\xFF\xD8\xFF") or decoded.startswith(b"\x89PNG")):
                logger.warning("[MCC Parse] FotoEntrega no es una imagen válida (JPG/PNG). Se asigna None.")
                return None

            return decoded
        except (binascii.Error, ValueError, Exception) as e:
            logger.warning(f"[MCC Parse] Error al decodificar FotoEntrega Base64: {str(e)}. Se asigna None.")
            return None

    @staticmethod
    def _parse_max_len_rut(value):
        value = MCCOrderService._clean_empty(value)
        if value is None:
            return None

        # Limpiar puntos y guiones opcionalmente para normalizar
        rut_limpio = str(value).strip()

        if len(rut_limpio) > 12:
            logger.warning(f"[MCC Parse] RUT '{rut_limpio}' excede los 12 caracteres. Se trunca.")
            return rut_limpio[:12]

        return rut_limpio

    @staticmethod
    def _normalize_item(item: dict, target_folio=None) -> dict:
        data = {}

        for json_key, model_field in MCCOrderService.FIELD_MAP.items():
            raw_value = item.get(json_key)

            if model_field == "FolioDocumento":
                folio_calculado = MCCOrderService._extract_folio(raw_value, target_folio)
                data[model_field] = MCCOrderService._parse_int(folio_calculado, model_field)

            elif model_field in MCCOrderService.DECIMAL_FIELDS:
                data[model_field] = MCCOrderService._parse_decimal(raw_value, model_field)

            elif model_field in MCCOrderService.INT_FIELDS:
                data[model_field] = MCCOrderService._parse_int(raw_value, model_field)

            elif model_field in MCCOrderService.DATE_FIELDS:
                data[model_field] = MCCOrderService._parse_datetime(raw_value, model_field)

            elif model_field == "DocumentoImagen":
                data[model_field] = MCCOrderService._parse_pdf_document(raw_value)
            
            elif model_field == "FotoEntrega":
                data[model_field] = MCCOrderService._parse_jpg_image(raw_value)

            elif model_field == "RutRecibe":
                data[model_field] = MCCOrderService._parse_max_len_rut(raw_value)

            else:
                cleaned = MCCOrderService._clean_empty(raw_value)
                data[model_field] = str(cleaned) if cleaned is not None else None

        columnas_validas = {c.name for c in NumeroReferencia.__table__.columns}
        return {k: v for k, v in data.items() if k in columnas_validas}

    @staticmethod
    def _values_equal(old_value, new_value):
        if old_value is None and new_value is None:
            return True

        if isinstance(old_value, memoryview):
            old_value = old_value.tobytes()

        if isinstance(new_value, memoryview):
            new_value = new_value.tobytes()

        if isinstance(old_value, Decimal):
            old_value = Decimal(str(old_value))

        if isinstance(new_value, Decimal):
            new_value = Decimal(str(new_value))

        return old_value == new_value

    @staticmethod
    def _detect_changes(registro_existente: NumeroReferencia, data_nueva: dict):
        cambios = {}

        for campo, valor_nuevo in data_nueva.items():
            valor_actual = getattr(registro_existente, campo, None)

            # Si el nuevo valor es None en campos binarios, NO sobreescribir la imagen existente en la BD
            if campo in {"DocumentoImagen", "FotoEntrega"} and valor_nuevo is None:
                continue

            if not MCCOrderService._values_equal(valor_actual, valor_nuevo):
                cambios[campo] = valor_nuevo

        return cambios

    # PERSISTENCIA SQL
    @staticmethod
    def save_json_to_sql(payload: dict, target_folio=None):
        """
        Recibe el payload JSON y opcionalmente el target_folio (número DTE consultado)
        para asegurar que la inserción/actualización se asocie al folio correcto.
        """
        logger.info(f"Save Folio: {target_folio}")

        registros = payload.get("data", [])

        if not registros:
            logger.warning("[MCC] No hay registros para procesar")
            return {
                "ok": False,
                "insertados": 0,
                "actualizados": 0,
                "omitidos": 0,
                "errores": ["No hay datos en payload['data']"],
                "detalle": []
            }

        if isinstance(registros, dict):
            registros = [registros]

        insertados = 0
        actualizados = 0
        omitidos = 0
        errores = []
        detalle = []

        try:
            for idx, item in enumerate(registros, start=1):
                normalizado = None
                try:
                    # Normalización de los datos de entrada
                    normalizado = MCCOrderService._normalize_item(item, target_folio=target_folio)
                    
                    # Determinación robusta del folio
                    folio = target_folio or normalizado.get("FolioDocumento") or item.get("DocuCliente")

                    if folio is None:
                        raise ValueError("No se pudo determinar un FolioDocumento válido para el registro")

                    # Búsqueda en base de datos
                    existente = NumeroReferencia.obtener_ultimo_por_folio(folio)

                    # INSERCIÓN
                    if not existente:
                        nuevo = NumeroReferencia(**normalizado)

                        db.session.add(nuevo)
                        insertados += 1
                        
                        detalle.append({
                            "indice": idx,
                            "folio": folio,
                            "estado_transporte": normalizado.get("EstadoTransporte"),
                            "fechaentrega": normalizado.get("FechaEntregaTransporte"), 
                            "documentoPDF": normalizado.get("DocumentoImagen") is not None,
                            "fotoEntrega": normalizado.get("FotoEntrega") is not None,
                            "rutrecibe": normalizado.get("RutRecibe") is not None,
                            "accion": "insertado"
                        })
                        continue

                    # ACTUALIZACIÓN O OMISIÓN
                    cambios = MCCOrderService._detect_changes(existente, normalizado)

                    if not cambios:
                        omitidos += 1
                        detalle.append({
                            "indice": idx,
                            "folio": folio,
                            "estado_transporte": getattr(existente, "EstadoTransporte", None),
                            "fechaentrega": getattr(existente, "FechaEntregaTransporte", None),
                            "documentoPDF": getattr(existente, "DocumentoImagen", None) is not None,
                            "fotoEntrega": getattr(existente, "FotoEntrega", None) is not None,
                            "rutrecibe": getattr(existente, "RutRecibe", None) is not None,
                            "accion": "omitido",
                            "motivo": "Sin cambios respecto al registro existente"
                        })
                        continue

                    existente.actualizar_desde_dict(cambios)
                    actualizados += 1

                    detalle.append({
                        "indice": idx,
                        "folio": folio,
                        "estado_transporte": getattr(existente, "EstadoTransporte", None),
                        "fechaentrega": getattr(existente, "FechaEntregaTransporte", None),
                        "documentoPDF": getattr(existente, "DocumentoImagen", None) is not None,
                        "fotoEntrega": getattr(existente, "FotoEntrega", None) is not None,
                        "rutrecibe": getattr(existente, "RutRecibe", None) is not None,
                        "accion": "actualizado",
                        "campos_actualizados": list(cambios.keys())
                    })

                except Exception as e:
                    logger.error(f"[MCC] Error procesando registro índice {idx}: {str(e)}", exc_info=True)
                    errores.append({
                        "indice": idx,
                        "folio": target_folio or item.get("DocuCliente"),
                        "error": str(e),
                        "itemOriginal": item,
                        "normalizado": normalizado
                    })

            # Guardado final de transacciones validas
            if insertados > 0 or actualizados > 0:
                db.session.commit()

            logger.info(
                f"[MCC] Proceso finalizado. Insertados={insertados}, "
                f"Actualizados={actualizados}, Omitidos={omitidos}, Errores={len(errores)}"
            )

            # Integración HANA
            registros_hana = []
            for d in detalle:
                if d["accion"] not in {"insertado", "actualizado"}:
                    continue

                if not d.get("estado_transporte"):
                    continue

                urlDocumento = None
                if d.get("fotoEntrega") or d.get("documentoPDF"):
                    url_base = os.getenv('URL_documentoMCC', '')
                    urlDocumento = f"{url_base}/{d['folio']}" if url_base else None

                registros_hana.append({
                    "folio": d["folio"],
                    "estado": d["estado_transporte"],
                    "fechaentrega": d["fechaentrega"],
                    "urlDocumento": urlDocumento 
                })

            if registros_hana:
                logger.info(f"[HANA] Registros a actualizar en HANA: {len(registros_hana)}")
                actualizar_estado_transporte_en_hana(registros_hana)

            return {
                "ok": len(errores) == 0,
                "insertados": insertados,
                "actualizados": actualizados,
                "omitidos": omitidos,
                "errores": errores,
                "detalle": detalle
            }

        except Exception as e:
            db.session.rollback()
            logger.error(f"[MCC] Error fatal al confirmar en base de datos: {str(e)}", exc_info=True)
            return {
                "ok": False,
                "insertados": 0,
                "actualizados": 0,
                "omitidos": omitidos,
                "errores": [str(e)],
                "detalle": []
            }
        


def actualizar_estado_transporte_en_hana(registros):

    if not registros:
        logger.info("[MCC] No hay registros para actualizar en HANA.")
        return

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            UPDATE "CLPRDMAKITA"."ODLN"
            SET "U_EtapaTransporte" = ?, "U_FechaEntregaTransporte" = ?  
            WHERE "FolioNum" = ?
        """

        actualizados = 0

        for r in registros:
            cursor.execute(query, (r["estado"], r["fechaentrega"], r["folio"]))
            actualizados += cursor.rowcount

        connection.commit()

        logger.info("[HANA] Actualización HANA completada | Registros=%s", actualizados)


        folio_documento = r["folio"]
        
        actualizarURLxfolio(folio_documento)


    except Exception as e:
        logger.error(
            "[HANA] Error al actualizar HANA", exc_info=True )
        
    finally:
        try:
            cursor.close()
            connection.close()
        except Exception:
            pass



def actualizarURLxfolio(folio_documento): 
    try:

        conn_sql = get_connectionSQL()
        cursor_sql = conn_sql.cursor()  

        connection = get_connection()
        cursor = connection.cursor()

        query_sql = """
                    SELECT FolioDocumento
                    , case when DocumentoImagen is null then FotoEntrega else DocumentoImagen end as 'ImgDocumento' 
                    FROM MCC.dbo.mcc_numerosReferencia
                    WHERE FolioDocumento = ?
                """
        cursor_sql.execute(query_sql, (folio_documento,))
        resultado = cursor_sql.fetchone()  # Obtenemos solo el campo de la imagen (PDF o JPG)        
        
        urlDocumento = None

        if resultado.ImgDocumento is not None:

            urlDocumento = f"{os.getenv('URL_documentoMCC')}/{folio_documento}"
            logger.info(f"[MCC] URL a actualizar para FolioDocumento={folio_documento} -> {urlDocumento}")

        else:
            logger.info(f"[MCC] No hay documento PDF ni foto para FolioDocumento={folio_documento}, se dejará UrlImgTracking como NULL en HANA")


        query = """
            UPDATE "CLPRDMAKITA"."ODLN"
            SET "U_UrlImgTransporte" = ?  
            WHERE "FolioNum" = ?
        """

        cursor.execute(query, (urlDocumento, folio_documento))
        connection.commit()

        logger.info(f"[HANA] URL de documento actualizada en HANA para FolioNum={folio_documento}")

        #llamar actualziación de retiros en MCL y cargados en Birumen
        return (True, f"URL actualizada en HANA para FolioNum={folio_documento}, URL: {urlDocumento}")


    except Exception as e:
        logger.error(f"[HANA] Error al actualizar URL en HANA para FolioNum={folio_documento}", exc_info=True )
        actualizar_documentos_retirosBirumen(folio_documento)
        
    finally:
        try:
            
            if conn_sql:
                cursor_sql.close()
                conn_sql.close()

            if connection:
                cursor.close()
                connection.close()

        except Exception:
            pass


def actualizar_documentos_retirosBirumen(folio_documento):

    urlDocumento = None
    etapaTransporte = None

    try:

        conn_sql = get_connectionSQL()
        cursor_sql = conn_sql.cursor()  

        connection = get_connection()
        cursor = connection.cursor()

        query_bir = """
                    Select Folio
                    From mcc.dbo.DocumentosPDF
                    WHERE Folio = ?
                """
        cursor_sql.execute(query_bir, (folio_documento,))
        resultadoBir = cursor_sql.fetchall()       
        

        if resultadoBir:

            urlDocumento = f"{os.getenv('URL_birumen')}/{folio_documento}"
            etapaTransporte = "RETIRA MCL"
            logger.info(f"[MCC] URL a actualizar para FolioDocumento={folio_documento} -> {urlDocumento}")

        else:
            logger.info(f"[MCC] No hay documento Retirado en Birumen PDF para FolioDocumento={folio_documento}, se dejará UrlImgTracking como NULL en HANA")


        query = """
            UPDATE "CLPRDMAKITA"."ODLN"
            SET "U_UrlImgTransporte" = ?, "U_EtapaTransporte" = ?  
            WHERE "FolioNum" = ?
        """

        cursor.execute(query, (urlDocumento, etapaTransporte, folio_documento))
        connection.commit()

    except Exception as e:
        logger.error(
            f"[HANA] Error al actualizar URL con Datos BIRUMEN en HANA para FolioNum={folio_documento}", exc_info=True )
        
    finally:
        try:
            
            if conn_sql:
                cursor_sql.close()
                conn_sql.close()

            if connection:
                cursor.close()
                connection.close()

        except Exception:
            pass
