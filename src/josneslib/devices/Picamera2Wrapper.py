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
    
    def __init__(self, height: int = 480, width: int = 640, format: str = "BGR888", camera_num: int = 0):
        try:
            self.picam2 = Picamera2(camera_num=camera_num)
            
            # 1. Configuración limpia (SOLO las llaves que libcamera acepta)
            config = self.picam2.create_video_configuration(
                main={
                    "size": (width, height), 
                    "format": format
                }
            )
            self.picam2.configure(config)
            
            # 2. Iniciar la cámara
            self.picam2.start()

            # 3. Configurar FPS y controles DESPUÉS del start
            try:
                # El framerate se controla vía FrameDurationLimits
                # 50000 microsegundos = 20 FPS (1/0.05)
                fps_limit = 50000 
                self.picam2.set_controls({
                    "FrameDurationLimits": (fps_limit, fps_limit)
                })
                logger.info("✅ Framerate limitado a 20 FPS")
            except Exception as e:
                logger.warning(f"⚠️ No se pudo setear el framerate: {e}")

        except Exception as e:
            logger.error(f"❌ Error crítico inicializando Picamera2: {e}")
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
