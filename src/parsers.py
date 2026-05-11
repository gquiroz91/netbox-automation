import logging
import html
from lxml import etree
import ipaddress

logger = logging.getLogger(__name__)

class PfSenseParser:
    @staticmethod
    def parse_nat_rules(raw_xml: str) -> dict:
        logger.info("Normalización Jerárquica: Agrupando por Host Provisioning y NAT Rules...")
        try:
            root = etree.fromstring(raw_xml.encode('utf-8'))
            
            # 1. Mapeo de Redes (para Máscara y Gateway)
            network_map = []
            for iface in root.xpath('//interfaces/*'):
                ip = iface.findtext('ipaddr')
                mask = iface.findtext('subnet')
                if ip and mask and not ip.startswith('dhcp'):
                    net = ipaddress.ip_network(f"{ip}/{mask}", strict=False)
                    network_map.append({'network': net, 'cidr': mask, 'gateway': ip})

            # 2. Mapa de Aliases
            alias_map = {
                a.findtext('name'): a.findtext('address').split()[0]
                for a in root.xpath('//aliases/alias')
                if a.findtext('name') and a.findtext('address')
            }

            vm_inventory = {}
            for rule in root.xpath('//nat/rule'):
                if rule.find('disabled') is not None: continue

                target_name = rule.findtext('target', default='')
                dest_ip = alias_map.get(target_name, target_name)
                
                # Si la VM no está en el inventario, creamos su bloque de provisión
                if target_name not in vm_inventory:
                    net_info = next((nm for nm in network_map if ipaddress.ip_address(dest_ip) in nm['network']), None)
                    
                    vm_inventory[target_name] = {
                        "host_provisioning": {
                            "ip": dest_ip,
                            "mask": net_info['cidr'] if net_info else "24",
                            "gateway": net_info['gateway'] if net_info else None
                        },
                        "nat_rules": []
                    }

                # Agregamos la regla a la lista de la VM
                vm_inventory[target_name]["nat_rules"].append({
                    "source_net": rule.findtext('interface', default='wan').lower(),
                    "external_port": rule.findtext('destination/port', default=''),
                    "internal_port": rule.findtext('local-port', default=''),
                    "description": html.unescape(rule.findtext('descr', default='s/d')).strip()
                })

            return vm_inventory
        except Exception as e:
            logger.error(f"Falla en el motor de parseo: {e}")
            raise