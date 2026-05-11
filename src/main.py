# src/main.py
import os
import sys
import logging
import json
from dotenv import load_dotenv
from src.fetchers import PfSenseFetcher
from src.parsers import PfSenseParser
from src.syncers import NetboxSyncer

# 1. Bootstrapping: Carga inmutable de variables de entorno
ENV_PATH = "/usr/local/app/config/.env"
if not os.path.exists(ENV_PATH):
    print(f"CRÍTICO: No se encontró el archivo de entorno en {ENV_PATH}")
    sys.exit(1)

load_dotenv(dotenv_path=ENV_PATH)

# 2. Configuración centralizada de Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("/usr/local/app/logs/nb-engine.log")
    ]
)
logger = logging.getLogger("nb-engine-main")

def main():
    logger.info("=== Iniciando ciclo de sincronización NB-ENGINE ===")

    try:
        # --- FASE 1: Extracción (Fetch) ---
        logger.info("[Fase 1/3] Iniciando extracción de datos crudos...")
        fetcher = PfSenseFetcher(
            host=os.getenv("PFSENSE_HOST"),
            username=os.getenv("PFSENSE_USER"),
            password=os.getenv("PFSENSE_PASS")
        )
        raw_config = fetcher.get_config_xml()
        logger.info(f"Extracción exitosa. Tamaño: {len(raw_config)} bytes.")

        # --- FASE 2: Parseo (Inteligencia Central) ---
        logger.info("[Fase 2/3] Ejecutando normalización de datos...")
        parsed_data = PfSenseParser.parse_nat_rules(raw_config)
        
        # Auditoría visual rápida
        print(json.dumps(parsed_data, indent=4))

        # --- FASE 3: Sincronización (NetBox) ---
        logger.info("[Fase 3/3] Sincronización declarativa con lógica de Stubs...")
        syncer = NetboxSyncer(
            url=os.getenv("NETBOX_URL"), 
            token=os.getenv("NETBOX_TOKEN")
        )
        
        # Parámetros específicos de tu laboratorio
        syncer.sync_nat_rules(
            pf_name="VM-PFSENSE-113.202-LAB",
            cluster_name="Cluster-ESXi-232",
            rules=parsed_data
        )

        logger.info("=== Ciclo de sincronización finalizado con éxito ===")

    except Exception as e:
        logger.error(f"Fallo en la canalización principal: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()