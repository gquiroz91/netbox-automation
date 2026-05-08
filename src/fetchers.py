# src/fetchers.py
import logging
import paramiko

logger = logging.getLogger(__name__)

class PfSenseFetcher:
    """
    Proveedor de extracción para dispositivos pfSense usando SSH crudo.
    Responsabilidad única: Conectar, ejecutar comandos y devolver datos.
    """
    def __init__(self, host, username, password, port=22):
        self.host = host
        self.username = username
        self.password = password
        self.port = port

    def get_config_xml(self) -> str:
        """
        Extrae el archivo config.xml usando un exec_command no interactivo.
        """
        logger.info(f"Iniciando conexión SSH (Paramiko) con pfSense en {self.host}")
        
        # Inicializar cliente SSH
        client = paramiko.SSHClient()
        # Aceptar la llave ED25519 automáticamente (evita el error "authenticity of host can't be established")
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            client.connect(
                hostname=self.host,
                username=self.username,
                password=self.password,
                port=self.port,
                timeout=15,
                look_for_keys=False,
                allow_agent=False
            )
            
            logger.debug("Ejecutando lectura de /conf/config.xml (exec_command)")
            # exec_command bypassa el TTY interactivo y sus regex de prompts
            stdin, stdout, stderr = client.exec_command("cat /conf/config.xml")
            
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            if error and "No such file" in error:
                raise ValueError(f"No se encontró el archivo: {error}")
                
            if not output:
                raise ValueError("El comando se ejecutó, pero el output está vacío.")
                
            return output
            
        except Exception as e:
            logger.error(f"Error en el canal SSH extrayendo configuración: {e}")
            raise
        finally:
            client.close()
            logger.debug("Túnel SSH cerrado.")