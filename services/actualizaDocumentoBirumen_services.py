import os
from config.conn import get_connection
from config.connSQL import get_connectionSQL
from utils.logger import configurar_logger
from dotenv import load_dotenv
from models.folioBirumen_model import FolioBirumen

logger = configurar_logger()

class actualizar_documentos_retirosBirumen():

    @staticmethod
    def obtener_folios_birumen():
     
        try:

            conn_sql = get_connectionSQL()
            cursor_sql = conn_sql.cursor()  

            query_bir = """
                        Select Folio
                        From mcc.dbo.DocumentosPDF
                        where FechaCarga>= getdate()-45
                    """
            cursor_sql.execute(query_bir)
            resultadoBir = cursor_sql.fetchall()       

            folios = []

            for row in resultadoBir:
                folio = FolioBirumen(*row)
                folios.append(folio.to_dict())

            cursor_sql.close()
            conn_sql.close()

            return actualizar_documentos_retirosBirumen.actualizar_hana_birumen(folios)

        except Exception as e:
            logger.error("[MCL] Error al obtener folios BIRUMEN para HANA", exc_info=True )
                
        finally:
            try:
                    
                if conn_sql:
                    cursor_sql.close()
                    conn_sql.close()
        
            except Exception:
                    pass
        

    def actualizar_hana_birumen(registros):
        urlDocumento = None
        etapaTransporte = None

        try:
            conn = get_connection()
            cursor = conn.cursor()

            query = """
                    UPDATE "CLPRDMAKITA"."ODLN"
                    SET "U_UrlImgTransporte" = ?, "U_EtapaTransporte" = ?  
                    WHERE "FolioNum" = ?
                """

            etapaTransporte = "RETIRA MCL"

            for r in registros:

                folio_doc = r.get('folio')
                #extraer cada uno de los folios del resultadoBir para formar url del documento
                urlDocumento = f"{os.getenv('URL_birumen')}GuiaNo {folio_doc}"

                cursor.execute(query, (urlDocumento, etapaTransporte, folio_doc))
                conn.commit()

                logger.info(f"[HANA] Actualiza folio: {folio_doc} en HANA")


        except Exception as e:
            logger.error(
                f"[HANA] Error al actualizar URL con Datos BIRUMEN en HANA para FolioNum: {folio_doc}", exc_info=True )
            
        finally:
            try:

                if conn:
                    cursor.close()
                    conn.close()

            except Exception:
                pass
