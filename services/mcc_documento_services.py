from flask import Response

from models.numerosReferencias_model import NumeroReferencia
from utils.logger import configurar_logger

logger = configurar_logger()


class MCCDocumentoService:

    @staticmethod
    def get_pdf_by_folio(folio_documento: int):
        """
        Busca el último registro por FolioDocumento y, si contiene un PDF válido,
        lo retorna listo para visualización en navegador.
        """
        try:
            registro = NumeroReferencia.obtener_ultimo_por_folio(folio_documento)

            if not registro:
                return {
                    "ok": False,
                    "error": f"No se encontró registro para FolioDocumento={folio_documento}"
                }, 404

            if not registro.DocumentoImagen:
                return {
                    "ok": False,
                    "error": f"El registro con FolioDocumento={folio_documento} no tiene DocumentoImagen"
                }, 404

            contenido = bytes(registro.DocumentoImagen)

            # Validación de firma PDF
            if not contenido.startswith(b"%PDF"):
                return {
                    "ok": False,
                    "error": (
                        f"El contenido almacenado para FolioDocumento={folio_documento} "
                        f"no corresponde a un PDF válido"
                    )
                }, 400

            filename = f"folio_{folio_documento}.pdf"

            logger.info(
                f"[MCC_DOCUMENTO] PDF encontrado para FolioDocumento={folio_documento}, "
                f"Id={registro.Id}, size={len(contenido)} bytes"
            )

            return Response(
                contenido,
                mimetype="application/pdf",
                headers={
                    "Content-Disposition": f'inline; filename="{filename}"',
                    "Content-Length": str(len(contenido)),
                    "Cache-Control": "no-store"
                }
            ), 200

        except Exception as e:
            logger.error(
                f"[MCC_DOCUMENTO] Error al obtener PDF por FolioDocumento={folio_documento}: {str(e)}",
                exc_info=True
            )
            return {
                "ok": False,
                "error": f"Error interno al recuperar el PDF: {str(e)}"
            }, 500

    @staticmethod
    def get_pdf_info_by_folio(folio_documento: int):
        """
        Endpoint auxiliar opcional para diagnóstico rápido.
        Retorna metadata del PDF sin entregar el binario.
        """
        try:
            registro = NumeroReferencia.obtener_ultimo_por_folio(folio_documento)

            if not registro:
                return {
                    "ok": False,
                    "error": f"No se encontró registro para FolioDocumento={folio_documento}"
                }, 404

            if not registro.DocumentoImagen:
                return {
                    "ok": False,
                    "error": f"El registro con FolioDocumento={folio_documento} no tiene DocumentoImagen"
                }, 404

            contenido = bytes(registro.DocumentoImagen)
            firma = contenido[:4]
            is_pdf = firma == b"%PDF"

            return {
                "ok": True,
                "folio_documento": folio_documento,
                "id": registro.Id,
                "is_pdf": is_pdf,
                "size_bytes": len(contenido),
                "hex_header": firma.hex().upper(),
                "preview_url": f"/api/mcc/documento/folio/{folio_documento}" if is_pdf else None
            }, 200

        except Exception as e:
            logger.error(
                f"[MCC_DOCUMENTO] Error al consultar info PDF por FolioDocumento={folio_documento}: {str(e)}",
                exc_info=True
            )
            return {
                "ok": False,
                "error": f"Error interno al consultar metadata del PDF: {str(e)}"
            }, 500
