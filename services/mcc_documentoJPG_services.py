from flask import Response

from models.numerosReferencias_model import NumeroReferencia
from utils.logger import configurar_logger

logger = configurar_logger()


class MCCDocumentoJPGService:

    @staticmethod
    def get_jpg_by_folio(folio_documento: int):
        """
        Busca el último registro por FolioDocumento y, si contiene una imagen JPG/JPEG válida,
        la retorna lista para visualización en navegador.
        """
        try:
            registro = NumeroReferencia.obtener_ultimo_por_folio(folio_documento)

            if not registro:
                return {
                    "ok": False,
                    "error": f"No se encontró registro para FolioDocumento={folio_documento}"
                }, 404

            if not registro.FotoEntrega:
                return {
                    "ok": False,
                    "error": f"El registro con FolioDocumento={folio_documento} no tiene FotoEntrega"
                }, 404

            contenido = bytes(registro.FotoEntrega)

            # Validación de firma JPG/JPEG (FF D8 FF)
            if not contenido.startswith(b"\xFF\xD8\xFF"):
                return {
                    "ok": False,
                    "error": (
                        f"El contenido almacenado para FolioDocumento={folio_documento} "
                        f"no corresponde a una imagen JPG/JPEG válida"
                    )
                }, 400

            filename = f"folio_{folio_documento}.jpg"

            logger.info(
                f"[MCC_FOTO] JPG encontrado para FolioDocumento={folio_documento}, "
                f"Id={registro.Id}, size={len(contenido)} bytes"
            )

            return Response(
                contenido,
                mimetype="image/jpeg",
                headers={
                    "Content-Disposition": f'inline; filename="{filename}"',
                    "Content-Length": str(len(contenido)),
                    "Cache-Control": "no-store"
                }
            ), 200

        except Exception as e:
            logger.error(
                f"[MCC_FOTO] Error al obtener JPG por FolioDocumento={folio_documento}: {str(e)}",
                exc_info=True
            )
            return {
                "ok": False,
                "error": f"Error interno al recuperar la imagen JPG: {str(e)}"
            }, 500


    @staticmethod
    def get_jpg_info_by_folio(folio_documento: int):
        """
        Endpoint auxiliar de diagnóstico.
        Retorna metadata de la imagen JPG/JPEG sin entregar el binario.
        """
        try:
            registro = NumeroReferencia.obtener_ultimo_por_folio(folio_documento)

            if not registro:
                return {
                    "ok": False,
                    "error": f"No se encontró registro para FolioDocumento={folio_documento}"
                }, 404

            if not registro.FotoEntrega:
                return {
                    "ok": False,
                    "error": f"El registro con FolioDocumento={folio_documento} no tiene FotoEntrega"
                }, 404

            contenido = bytes(registro.FotoEntrega)
            firma = contenido[:3]
            is_jpg = firma == b"\xFF\xD8\xFF"

            return {
                "ok": True,
                "folio_documento": folio_documento,
                "id": registro.Id,
                "is_jpg": is_jpg,
                "size_bytes": len(contenido),
                "hex_header": firma.hex().upper(),
                "preview_url": (
                    f"/api/mcc/fotoentrega/folio/{folio_documento}"
                    if is_jpg else None
                )
            }, 200

        except Exception as e:
            logger.error(
                f"[MCC_FOTO] Error al consultar info JPG por FolioDocumento={folio_documento}: {str(e)}",
                exc_info=True
            )
            return {
                "ok": False,
                "error": f"Error interno al consultar metadata de la imagen JPG: {str(e)}"
            }, 500

