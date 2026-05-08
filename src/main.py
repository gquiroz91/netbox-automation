# src/main.py
import os
import sys
import logging
import json
from dotenv import load_dotenv
from src.fetchers import PfSenseFetcher

# 1. Bootstrapping: Carga inmutable de variables de entorno
ENV_PATH = "/usr/local/app/config/.env"
if not os.path.exists(ENV_PATH):
    print(f"CRÍTICO: No se encontró el archivo de entorno en {ENV_PATH}")
    sys.exit(1)

load_dotenv(dotenv_path=ENV_PATH)

# 2. Configuración centralizada de Logging
log_level = logging.DEBUG if os.getenv("DEBUG", "False").lower() == "true" else logging.INFO
logging.basicConfig(
    level=log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("/usr/local/app/logs/nb-engine.log")
    ]
)
logger = logging.getLogger("nb-engine-main")

def main():
    logger.info("=== Iniciando ciclo de sincronización NB-ENGINE ===")

    # Validación de dependencias de entorno
    PFSENSE_HOST = os.getenv("PFSENSE_HOST")
    PFSENSE_USER = os.getenv("PFSENSE_USER")
    PFSENSE_PASS = os.getenv("PFSENSE_PASS")

    if not all([PFSENSE_HOST, PFSENSE_USER, PFSENSE_PASS]):
        logger.critical("Faltan variables de entorno requeridas para pfSense. Abortando ejecución.")
        sys.exit(1)

    try:
        # --- FASE 1: Extracción (Fetch) ---
        logger.info("[Fase 1/3] Inicializando extracción de datos crudos...")
        fetcher = PfSenseFetcher(
            host=PFSENSE_HOST,
            username=PFSENSE_USER,
            password=PFSENSE_PASS
        )
        raw_config = fetcher.get_config_xml()
        logger.info(f"Extracción exitosa. Tamaño del payload XML: {len(raw_config)} bytes.")

        # --- FASE 2: Parseo e Inteligencia Central ---
        logger.info("[Fase 2/3] Ejecutando normalización de datos (lxml)...")
        from src.parsers import PfSenseParser
        parsed_nat_data = PfSenseParser.parse_nat_rules(raw_config)
        
        # --- NUEVO: Volcado de Auditoría ---
        logger.info("=== AUDITORÍA DE DATOS NORMALIZADOS ===")
        # Volcamos la lista de diccionarios en formato JSON identado para fácil lectura
        print(json.dumps(parsed_nat_data, indent=4))
        logger.info("=======================================")

        # --- FASE 3: Sincronización (Pendiente) ---
        logger.info("[Fase 3/3] Sincronización ciega contra NetBox (En desarrollo)")
        # from src.syncers import NetboxSyncer
        # syncer = NetboxSyncer(url=os.getenv("NETBOX_URL"), token=os.getenv("NETBOX_TOKEN"))
        # syncer.sync_nat_mappings(parsed_data)

        logger.info("=== Ciclo finalizado ===")

    except Exception as e:
        logger.error(f"Fallo en la canalización principal: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()