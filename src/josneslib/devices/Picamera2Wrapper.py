"""
Wrappers y adapters para dispositivos que no son directamente instanciables.
"""

from numpy import size
from picamera2 import Picamera2

import logging

logger = logging.getLogger(__name__)

class Picamera2Wrapper:
    """
    Wrapper para Picamera2 que permite instanciación compatible con el patrón genérico.
    
    En lugar de:
        picam2 = Picamera2()
        config = picam2.create_preview_configuration(main={"size": (640, 480), ...})
        picam2.configure(config)
        picam2.start()
    
    Usa:
        cam = Picamera2Wrapper(size=(640, 480), format="RGB888")
    
    Y gestiona todo internamente.
    """
    
    def __init__(self, height: int = 480, width: int = 640, format: str = "RGB888", camera_num: int = 0):
        """
        Inicializa la cámara con la configuración especificada.
        
        Args:
            height: Altura de la resolución (ej: 480).
            width: Anchura de la resolución (ej: 640).
            format: Formato de píxeles (ej: "RGB888").
            camera_num: Índice de la cámara (0 para la primera).
        """
        try:
            logger.debug(f"[Picamera2Wrapper] Inicializando cámara {camera_num} a {width}x{height}")
            
            # 1. Instanciar Picamera2
            self.picam2 = Picamera2(camera_num=camera_num)
            
            # 2. Crear configuración de preview (es la más eficiente para captura directa a numpy)
            # Usamos 'main' para definir el stream principal que consumirá capture_array
            config = self.picam2.create_preview_configuration(
                main={
                    "size": (width, height), 
                    "format": format
                }
            )
            
            # 3. Aplicar la configuración al hardware
            self.picam2.configure(config)
            # self.picam2.set_controls({"AfMode": 2})
            logger.debug("[Picamera2Wrapper] Configuración aplicada exitosamente")
            
            # 4. Iniciar la cámara
            # Si por alguna razón ya estaba iniciada (sucede en re-instanciaciones rápidas),
            # atrapamos el error para que no truene el flujo.
            try:
                self.picam2.start()
                logger.info("✅ Picamera2 iniciada y lista para capturar")
                 # ✅ Autofocus continuo — DESPUÉS de start()
                self.picam2.set_controls({
                    "AfMode": 2,        # 0=Manual, 1=Auto(single), 2=Continuo
                    "AfSpeed": 1,       # 0=Normal, 1=Rápido
                    "AfRange": 0,       # 0=Normal, 1=Macro, 2=Full
                })
                logger.info("✅ Picamera2 iniciada con autofocus continuo")
            except Exception as start_err:
                logger.warning(f"⚠️ La cámara ya estaba en ejecución o tardó en responder: {start_err}")
                
        except Exception as e:
            logger.error(f"❌ Error crítico inicializando Picamera2: {e}", exc_info=True)
            raise
    
    def capture_array(self, *args, **kwargs):
        """Delega a picam2.capture_array() - retorna frame como numpy array."""
        return self.picam2.capture_array(*args, **kwargs)
    
    def start(self):
        """Inicia la captura."""
        self.picam2.start()
    
    def stop(self):
        try:
            if self.picam2:
                self.picam2.stop()
                self.picam2.close() # <--- CRUCIAL: Esto mata al proceso hijo
                logger.info("Cámara cerrada y proceso hijo liberado")
        except Exception as e:
            logger.error(f"Error cerrando cámara: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
