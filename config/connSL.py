import os
import logging
import requests

logger = logging.getLogger(__name__)

class SAPServiceLayerManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SAPServiceLayerManager, cls).__new__(cls)
            cls._instance.session = None
            cls._instance.sl_base = os.getenv("SL_BASE")
            cls._instance.sl_user = os.getenv("SL_USER")
            cls._instance.sl_pass = os.getenv("SL_PASS")
            cls._instance.sl_company = os.getenv("SL_COMPANY")
        return cls._instance

    def _login(self):
        """Inicia una nueva sesión en SAP Service Layer."""
        login_url = f"{self.sl_base}/Login"
        payload = {
            "CompanyDB": self.sl_company,
            "UserName": self.sl_user,
            "Password": self.sl_pass
        }

        session = requests.Session()
        session.verify = False  # Desactivar verificación SSL para entornos dev/self-signed

        try:
            response = session.post(login_url, json=payload, timeout=30)
            if response.status_code == 200:
                logger.info("Nueva conexión iniciada con SAP Service Layer.")
                self.session = session
                return True
            else:
                logger.error(f"Error al autenticar en SAP SL: {response.text}")
                self.session = None
                return False
        except Exception as e:
            logger.error(f"Excepción durante Login en SAP SL: {str(e)}")
            self.session = None
            return False

    def _is_session_valid(self):
        """Valida si la sesión actual sigue activa realizando una petición liviana."""
        if not self.session:
            return False

        try:
            # Petición super liviana ($top=1) para verificar validez del token/cookie B1SESSION
            ping_url = f"{self.sl_base}/Items?$top=1&$select=ItemCode"
            response = self.session.get(ping_url, timeout=5)
            
            # Si responde 200, la sesión está totalmente viva
            if response.status_code == 200:
                return True
            
            # Si el status es 401 (Unauthorized) u otro error de auth, la sesión murió
            logger.warning(f"Sesión expirada o inválida (Status: {response.status_code}). RE-LOGIN requerido.")
            return False
        except Exception as e:
            logger.warning(f"Error al validar sesión existente: {str(e)}")
            return False

    def get_session(self):
        """
        Retorna una sesión activa. 
        Reutiliza la existente o genera un nuevo Login si expiró.
        """
        if not self._is_session_valid():
            logger.info("Renovando sesión con SAP Service Layer...")
            if not self._login():
                raise RuntimeError("No se pudo establecer conexión con SAP Service Layer.")
        else:
            logger.info("Reutilizando sesión activa de SAP Service Layer.")

        return self.session


# Instancia única para importar en cualquier módulo de tu aplicación
sap_manager = SAPServiceLayerManager()

def obtener_session_sap():
    # enviar funcion de conexion SL
    return sap_manager.get_session()
