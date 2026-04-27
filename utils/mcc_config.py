import json
import os
import logging

logger = logging.getLogger(__name__)

def get_mcc_accounts():
    raw = os.getenv("MCC_ACCOUNTS", "")

    if not raw:
        logger.error("MCC_ACCOUNTS no está definido")
        return []

    try:
        accounts = json.loads(raw)

        if not isinstance(accounts, list):
            raise ValueError("MCC_ACCOUNTS debe ser una lista")

        logger.info("Cuentas MCC cargadas: %d", len(accounts))
        
        return accounts

        
    except Exception as e:
        logger.error(
            "Error parseando MCC_ACCOUNTS: %s | valor=%r",
            e, raw
        )
        return []

