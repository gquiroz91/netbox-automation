import pynetbox
import re
import logging

logger = logging.getLogger("src.syncers")

class NetboxSyncer:
    def __init__(self, url, token):
        self.nb = pynetbox.api(url, token=token)

    def _provision_host(self, vm, prov_data):
        """Aprovisiona red, hereda VRF y establece relación NAT."""
        ip, mask, gw_ip = prov_data['ip'], prov_data['mask'], prov_data['gateway']
        full_ip = f"{ip}/{mask}"
        
        # 1. Resolución de VRF y Gateway IP Object
        vrf_id, fw_ip_id = None, None
        if gw_ip:
            fw_res = self.nb.ipam.ip_addresses.get(address=gw_ip)
            if fw_res:
                fw_ip_id = fw_res.id
                vrf_id = fw_res.vrf.id if fw_res.vrf else None

        # 2. Interfaz de Red
        iface = self.nb.virtualization.interfaces.get(virtual_machine_id=vm.id, name="Management")
        if not iface: 
            iface = self.nb.virtualization.interfaces.create(virtual_machine=vm.id, name="Management")

        # 3. IP Address (Scrubbing de duplicados y actualización de máscara/VRF/NAT)
        ip_obj = self.nb.ipam.ip_addresses.get(address=ip)
        payload = {
            "address": full_ip, "vrf": vrf_id, "status": "active",
            "assigned_object_type": "virtualization.vminterface", "assigned_object_id": iface.id,
            "nat_outside": fw_ip_id
        }

        if ip_obj: ip_obj.update(payload)
        else: ip_obj = self.nb.ipam.ip_addresses.create(**payload)

        # 4. Primaria
        if not vm.primary_ip4 or vm.primary_ip4.id != ip_obj.id:
            vm.update({"primary_ip4": ip_obj.id})
        
        return ip.split('.')[-1]

    def sync_nat_rules(self, pf_name, rules, cluster_name=None):
        """Sincroniza inventario jerárquico y vincula al Hypervisor físico."""
        
        # Discovery del Hypervisor (Device) a través del Cluster
        target_device_id = None
        if cluster_name:
            cluster = self.nb.virtualization.clusters.get(name=cluster_name)
            if cluster:
                # El campo en Device es 'cluster_id'
                devices = self.nb.dcim.devices.filter(cluster_id=cluster.id)
                host_node = next(iter(devices), None)
                if host_node:
                    target_device_id = host_node.id

        for alias, data in rules.items():
            vm = self.nb.virtualization.virtual_machines.get(name=alias)
            if not vm: vm = self.nb.virtualization.virtual_machines.get(name=f"STUB-{alias}")

            if vm:
                octet = self._provision_host(vm, data['host_provisioning'])

                # Tabla Determinística
                slots = {i: {"name": "Disponible", "wan": 20000+(int(octet)*10)+i, "lan": "—", "status": "⚪"} for i in range(10)}
                for r in data['nat_rules']:
                    try:
                        ext = int(r['external_port'])
                        sid = ext % 10
                        slots[sid] = {"name": r['description'], "wan": ext, "lan": r['internal_port'], "status": "🟢 **Activo**"}
                    except: continue

                table = f"### 🌐 Redirección de puertos\n"
                table += "| Slot | Servicio | WAN Port | LAN Port | Estado |\n|:---:|:---|:---:|:---:|:---:|\n"
                for i, s in slots.items():
                    table += f"| {i} | {s['name']} | `{s['wan']}` | {s['lan']} | {s['status']} |\n"

                # IMPACTO FINAL: El campo correcto es 'device' (no host)
                vm.update({
                    "comments": table,
                    "device": target_device_id
                })
                logger.info(f"Sincronizado: {alias} -> Host ID: {target_device_id}")