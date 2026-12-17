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
from models.numerosReferencias_model import NumeroReferencia
from utils.logger import configurar_logger
from services.authenticator_services import MCCAuthenticator
from config.conn import get_connection
from config.connSQL import get_connectionSQL

logger = configurar_logger()

class MCCOrderService:

    FIELD_MAP = {
        "Alto": "Alto", "Ancho": "Ancho", "Largo": "Largo", "Bultos": "Bultos",
        "Categoria": "CategoriaDespacho", "CodigoCliente": "CodigoCliente",
        "DocuCliente": "FolioDocumento", "Estado": "EstadoTransporte",
        "FechaDocEscaneado": "FechaDocEscaneado", "FechaEntrega": "FechaEntregaTransporte",
        "FechaFoto": "FechaFoto", "FechaOrden": "FechaOrden", "KPV": "KPV",
        "Kfinal": "Kfinal", "LocDestino": "LocalDestino", "NombreRecibe": "NombreRecibe",
        "NumeroOrden": "NumeroOrden", "Pallets": "Pallets", "Peso": "Peso",
        "RutRecibe": "RutRecibe", "Documento": "DocumentoImagen", "Docu_jpg": "FotoEntrega"
    }

    DECIMAL_FIELDS = {"Alto", "Ancho", "Largo", "KPV", "Kfinal", "Peso"}
    INT_FIELDS = {"Bultos", "Pallets", "FolioDocumento"}
    DATE_FIELDS = {"FechaDocEscaneado", "FechaEntregaTransporte", "FechaFoto", "FechaOrden"}
    MAX_BINARY_SIZE = 15 * 1024 * 1024  # 15 MB

    @staticmethod
    def get_documentosDTE(number_dte, cuenta_mcc, idcliente):
        token_record = (
            APIToken.query
            #.filter_by(client_id=idcliente)
            .order_by(APIToken.id.desc())
            .first()
        )

        if not token_record:
            return {"error": "No existe contexto MCC autenticado"}, 401

        url = f"https://www.masterchilecargo.cl/apirest/index.php/referencia_mcc/{number_dte}"
        headers = {
            "Authorization": f"Bearer {token_record.access_token}",
            "Accept": "application/json"
        }

        response = requests.get(url, headers=headers, timeout=10)
        logger.info(f"[MCC] Consulta {url} FolioGUIA={number_dte} | status_code={response.status_code}")

        if response.status_code == 401:
            logger.warning(f"[MCC] Token MCC inválido o expirado para FolioGUIA={number_dte}. Intentando refrescar token...")
            #MCCAuthenticator.refresh_mcc_token(token_record)
            MCCAuthenticator.get_mcc_access_token(cuenta_mcc)
            # raise Exception("Sesión MCC inválida o expirada durante el proceso")

        return response.json(), response.status_code

    @staticmethod
    def _serializar_json_seguro(data):
        try:
            return json.dumps(data, ensure_ascii=False, default=str)
        except Exception:
            return str(data)

    @staticmethod
    def _extract_folio(raw_docu_cliente, target_folio=None):
        if not raw_docu_cliente:
            return target_folio
        folios_encontrados = re.findall(r'\d+', str(raw_docu_cliente))
        if not folios_encontrados:
            return target_folio
        if target_folio is not None:
            target_str = str(target_folio).strip()
            if target_str in folios_encontrados:
                return int(target_str)
        return int(folios_encontrados[0])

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
        if value is None: return None
        try:
            return Decimal(str(value).replace(",", "."))
        except (InvalidOperation, ValueError):
            raise ValueError(f"Campo {field_name}: decimal inválido -> {value}")

    @staticmethod
    def _parse_int(value, field_name):
        value = MCCOrderService._clean_empty(value)
        if value is None: return None
        try:
            return int(str(value))
        except (TypeError, ValueError):
            raise ValueError(f"Campo {field_name}: entero inválido -> {value}")

    @staticmethod
    def _parse_datetime(value, field_name):
        value = MCCOrderService._clean_empty(value)
        if value is None: return None
        formatos = [
            "%d/%m/%Y %H:%M:%S", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"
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
        if value is None: return None
        raw_value = str(value).strip()
        if "base64," in raw_value:
            raw_value = raw_value.split("base64,", 1)[1]
        try:
            decoded = base64.b64decode(raw_value, validate=True)
            if len(decoded) > MCCOrderService.MAX_BINARY_SIZE or not decoded.startswith(b"%PDF"):
                return None
            return decoded
        except Exception:
            return None

    @staticmethod
    def _parse_jpg_image(value):
        value = MCCOrderService._clean_empty(value)
        if value is None: return None
        raw_value = str(value).strip()
        if "base64," in raw_value:
            raw_value = raw_value.split("base64,", 1)[1]
        try:
            decoded = base64.b64decode(raw_value, validate=True)
            if len(decoded) > MCCOrderService.MAX_BINARY_SIZE or not (decoded.startswith(b"\xFF\xD8\xFF") or decoded.startswith(b"\x89PNG")):
                return None
            return decoded
        except Exception:
            return None

    @staticmethod
    def _parse_max_len_rut(value):
        value = MCCOrderService._clean_empty(value)
        if value is None: return None
        rut_limpio = str(value).strip()
        return rut_limpio[:12] if len(rut_limpio) > 12 else rut_limpio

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
        if old_value is None and new_value is None: return True
        if isinstance(old_value, memoryview): old_value = old_value.tobytes()
        if isinstance(new_value, memoryview): new_value = new_value.tobytes()
        if isinstance(old_value, Decimal): old_value = Decimal(str(old_value))
        if isinstance(new_value, Decimal): new_value = Decimal(str(new_value))
        return old_value == new_value

    @staticmethod
    def _detect_changes(registro_existente: NumeroReferencia, data_nueva: dict):
        cambios = {}
        for campo, valor_nuevo in data_nueva.items():
            valor_actual = getattr(registro_existente, campo, None)
            if campo in {"DocumentoImagen", "FotoEntrega"} and valor_nuevo is None:
                continue
            if not MCCOrderService._values_equal(valor_actual, valor_nuevo):
                cambios[campo] = valor_nuevo
        return cambios

    @staticmethod
    def save_json_to_sql(payload: dict, target_folio=None):
        registros = payload.get("data", [])
        if not registros:
            return {"ok": False, "insertados": 0, "actualizados": 0, "omitidos": 0, "errores": ["No hay datos"]}

        if isinstance(registros, dict):
            registros = [registros]

        insertados, actualizados, omitidos = 0, 0, 0
        errores, detalle = [], []

        try:
            for idx, item in enumerate(registros, start=1):
                normalizado = None
                try:
                    normalizado = MCCOrderService._normalize_item(item, target_folio=target_folio)
                    folio = target_folio or normalizado.get("FolioDocumento") or item.get("DocuCliente")
                    if folio is None:
                        raise ValueError("No se pudo determinar un FolioDocumento válido")

                    existente = NumeroReferencia.obtener_ultimo_por_folio(folio)

                    if not existente:
                        nuevo = NumeroReferencia(**normalizado)
                        db.session.add(nuevo)
                        insertados += 1
                        detalle.append({"folio": folio, "accion": "insertado", "estado_transporte": normalizado.get("EstadoTransporte"), "fechaentrega": normalizado.get("FechaEntregaTransporte")})
                        continue

                    cambios = MCCOrderService._detect_changes(existente, normalizado)
                    if not cambios:
                        omitidos += 1
                        continue

                    existente.actualizar_desde_dict(cambios)
                    actualizados += 1
                    detalle.append({"folio": folio, "accion": "actualizado", "estado_transporte": getattr(existente, "EstadoTransporte", None), "fechaentrega": getattr(existente, "FechaEntregaTransporte", None)})

                except Exception as e:
                    errores.append({"indice": idx, "folio": target_folio, "error": str(e)})

            if insertados > 0 or actualizados > 0:
                db.session.commit()

            # Preparar registros para actualización en HANA de manera unívoca
            registros_hana = []
            for d in detalle:
                if d["accion"] in {"insertado", "actualizado"} and d.get("estado_transporte"):
                    registros_hana.append({
                        "folio": d["folio"],
                        "estado": d["estado_transporte"],
                        "fechaentrega": d.get("fechaentrega")
                    })

            if registros_hana:
                actualizar_estado_transporte_en_hana(registros_hana)

            return {
                "ok": len(errores) == 0,
                "insertados": insertados,
                "actualizados": actualizados,
                "omitidos": omitidos,
                "errores": errores
            }

        except Exception as e:
            db.session.rollback()
            logger.error(f"[MCC] Error fatal en base de datos: {str(e)}", exc_info=True)
            return {"ok": False, "error": str(e)}


def actualizar_estado_transporte_en_hana(registros):
    if not registros:
        return

    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            UPDATE "CLPRDMAKITA"."ODLN"
            SET "U_EtapaTransporte" = ?, "U_FechaEntregaTransporte" = ?  
            WHERE "FolioNum" = ?
        """

        for r in registros:
            cursor.execute(query, (r["estado"], r["fechaentrega"], r["folio"]))
            # Actualizar individualmente la URL por cada folio procesado
            actualizarURLxfolio(r["folio"])

        connection.commit()
        logger.info("[HANA] Actualización masiva de estados completada correctamente.")

    except Exception as e:
        logger.error("[HANA] Error al actualizar estados en HANA", exc_info=True)
    finally:
        if cursor:
            try: cursor.close()
            except: pass
        if connection:
            try: connection.close()
            except: pass


def actualizarURLxfolio(folio_documento): 
    
    conn_sql = None
    connection = None

    try:
        conn_sql = get_connectionSQL()
        cursor_sql = conn_sql.cursor()  

        connection = get_connection()
        cursor = connection.cursor()

        query_sql = """
            SELECT TOP 1 FolioDocumento, 
            case when DocumentoImagen is null then FotoEntrega else DocumentoImagen end as 'ImgDocumento' 
            FROM MCC.dbo.mcc_numerosReferencia
            WHERE FolioDocumento = ?
            ORDER BY id DESC
        """
        cursor_sql.execute(query_sql, (folio_documento,))
        resultado = cursor_sql.fetchone()  
        
        urlDocumento = None
        if resultado and resultado.ImgDocumento is not None:
            url_base = os.getenv('URL_documentoMCC', '')
            urlDocumento = f"{url_base}/{folio_documento}" if url_base else None

        query = """
            UPDATE "CLPRDMAKITA"."ODLN"
            SET "U_UrlImgTransporte" = ?  
            WHERE "FolioNum" = ?
        """
        cursor.execute(query, (urlDocumento, folio_documento))
        connection.commit()

        return True, f"URL actualizada en HANA para FolioNum={folio_documento}"

    except Exception as e:
        logger.error(f"[HANA] Error al actualizar URL en HANA para FolioNum={folio_documento}", exc_info=True)
    finally:
        try:
            if conn_sql:
                cursor_sql.close()
                conn_sql.close()
            if connection:
                cursor.close()
                connection.close()
        except:
            pass

        