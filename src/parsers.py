# src/parsers.py
import logging
from lxml import etree

logger = logging.getLogger(__name__)

class PfSenseParser:
    """
    Inteligencia central para normalización de datos de pfSense.
    Responsabilidad única: Transformar XML crudo en estructuras de datos agnósticas.
    """
    
    @staticmethod
    def parse_nat_rules(raw_xml: str) -> list:
        """
        Aplica la Ecuación de Puertos buscando reglas de Port Forward.
        Devuelve una lista de diccionarios normalizados.
        """
        logger.info("Iniciando parseo de payload XML (Mapeo NAT / Port Forwarding)...")
        import html # Añadido para decodificar entidades HTML como &oacute;

        try:
            root = etree.fromstring(raw_xml.encode('utf-8'))
            normalized_rules = []
            nat_rules = root.xpath('//nat/rule')
            
            for rule in nat_rules:
                if rule.find('disabled') is not None:
                    continue

                # 1. Origen: Puede ser 'address' o 'network'
                source = rule.findtext('source/address') or rule.findtext('source/network') or 'any'
                
                # 2. Destino: Puede ser 'address' o 'network' (Acá vive el "WAN address")
                destination = rule.findtext('destination/address') or rule.findtext('destination/network') or 'any'
                
                # 3. Puerto Externo: pfSense lo anida DENTRO del nodo destination
                external_port = rule.findtext('destination/port', default='')
                
                # 4. Target/Local: IP y puerto interno
                internal_ip = rule.findtext('target', default='')
                internal_port = rule.findtext('local-port', default='')
                
                # 5. Limpieza de Descripción
                raw_desc = rule.findtext('descr', default='Sin descripcion')
                description = html.unescape(raw_desc).strip()

                normalized_rules.append({
                    'source': source,
                    'destination': destination,
                    'external_port': external_port,
                    'internal_ip': internal_ip,
                    'internal_port': internal_port,
                    'description': description
                })

            logger.info(f"Normalización completada. Se extrajeron {len(normalized_rules)} reglas NAT activas.")
            return normalized_rules

        except etree.XMLSyntaxError as e:
            logger.error(f"Falla crítica de integridad en el XML crudo: {e}")
            raise
        except Exception as e:
            logger.error(f"Falla sistémica en el motor de parseo: {e}")
            raise