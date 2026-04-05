import threading
import time
import logging
from josneslib import Flow

logger = logging.getLogger(__name__)


class FlowRunner:
    """
    Ejecuta un Flow en background con control de start/stop.
    Permite acceso a la instancia del Flow mientras se ejecuta.
    """
    
    def __init__(self, flow_instance: Flow):
        self.flow = flow_instance
        self.running = False
        self.thread: threading.Thread | None = None
        self._lock = threading.Lock()
    
    def start(self):
        """Inicia el loop del flow en un thread daemon."""
        try:
            logger.debug("[FlowRunner.start] Iniciando flow en background")
            with self._lock:
                if self.running:
                    logger.warning("[FlowRunner.start] ⚠️ Flow ya está en ejecución")
                    return
                
                self.running = True
                self.thread = threading.Thread(target=self._run_loop, daemon=True)
                self.thread.start()
                logger.info("[FlowRunner.start] ✅ Thread iniciado")
        except Exception as e:
            logger.error(f"[FlowRunner.start] ❌ Error al iniciar: {str(e)}", exc_info=True)
            self.running = False
            raise
    
    def stop(self):
        """Detiene el loop del flow de forma segura y espera a que limpie."""
        try:
            logger.debug("[FlowRunner.stop] Solicitando parada de thread")
            with self._lock:
                if not self.running:
                    return
                self.running = False
            
            if self.thread and self.thread.is_alive():
                # Esperamos a que el thread muera. 
                # Si el thread muere, ya ejecutó el finally del _run_loop (donde está el cleanup)
                self.thread.join(timeout=3.0) 
                
                if self.thread.is_alive():
                    logger.warning("[FlowRunner.stop] ⚠️ El thread no murió a tiempo, limpieza forzada")
                else:
                    logger.info("[FlowRunner.stop] ✅ Thread finalizado correctamente")
                    
        except Exception as e:
            logger.error(f"[FlowRunner.stop] ❌ Error: {e}", exc_info=True)

    def _run_loop(self):
        """Loop con bloque finally para asegurar limpieza total."""
        try:
            logger.info("[FlowRunner._run_loop] Loop iniciado")
            while self.running:
                self.flow.run()
                time.sleep(0.005) # Un poquito más rápido que 0.01
        except Exception as e:
            logger.error(f"[FlowRunner._run_loop] ❌ Error en loop: {e}", exc_info=True)
        finally:
            # EL CAMBIO CRUCIAL: 
            # El finally garantiza que esto corra sí o sí antes de que el thread muera
            logger.debug("[FlowRunner._run_loop] Ejecutando limpieza del Flow...")
            try:
                self.running = False # Asegurar estado
                self.flow.stop() 
            except Exception as stop_error:
                logger.error(f"Error en flow.stop(): {stop_error}")
            logger.info("[FlowRunner._run_loop] ✅ Recursos liberados y thread terminado")
    
    def is_running(self) -> bool:
        """Retorna si el flow está en ejecución."""
        return self.running
    
    def get_flow(self) -> Flow:
        """Retorna la instancia del Flow para acceder a métodos como get_frame()."""
        return self.flow
