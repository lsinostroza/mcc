import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
import os
from logging import getLogger

load_dotenv()

logger = getLogger(__name__)

class EnvioCorreoMCC:

    @staticmethod
    def enviarCorreoFinalizaMCC(nombre_cuenta: str, id_ejecucion: str, total_hana: int, procesados: int, errores: list):
        """
        Envía correo informando el resultado del proceso MCC
        """

        # Fecha en formato legible
        now = datetime.now()
        months = (
            "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
        )
        msgfecha = f"{now.day} de {months[now.month - 1]} del {now.year}"

        # Parámetros correo
        remitente = "sistemas@makita.cl"
        destinatarios = ["lsanchez@makita.cl"]
        asunto = "Resultado Proceso Transporte MCC"

        total_errores = len(errores) if isinstance(errores, (list, dict)) else errores

        cuerpo = f"""
Se informa:

El proceso de carga y revisión de documentos a través de MCC ha finalizado con el siguiente resultado:

- Cuenta MCC       : {nombre_cuenta}
- Total Documentos en SAP       : {total_hana}
- Registros OK     : {procesados}
- Registros Error  : {total_errores}    (documentos no encontrados en MCC o con error en consulta)
- ID Ejecución     : {id_ejecucion}

Fecha ejecución: {msgfecha}

Atte.
Sistemas MCL
"""

        # Crear mensaje
        mensaje = MIMEMultipart()
        mensaje["From"] = remitente
        mensaje["To"] = ", ".join(destinatarios)
        mensaje["Subject"] = asunto
        mensaje.attach(MIMEText(cuerpo, "plain"))

        # Enviar correo
        try:
            sesion = smtplib.SMTP(os.getenv("SMTP_SERVER"), os.getenv("SMTP_PORT"))
            sesion.starttls()
            sesion.login(remitente, os.getenv("SMTP_PASSWORD"))
            sesion.sendmail(remitente, destinatarios, mensaje.as_string())
            sesion.quit()
        
        except Exception as e:
            logger.error(f"Error enviando correo MCC: {e}")
            

