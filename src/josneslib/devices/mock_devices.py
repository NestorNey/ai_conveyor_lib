"""
Mock devices for development/testing on non-Raspberry Pi hardware.
These replicate the interface of real hardware devices without requiring GPIO.
"""
import logging

logger = logging.getLogger(__name__)


class MockServo:
    """Mock Servo that logs commands instead of controlling GPIO."""
    
    def __init__(self, pin=None):
        self.pin = pin
        self.angle = 0
        logger.debug(f"[MockServo] Inicializado en pin {pin}")
    
    @property
    def value(self):
        """Getter para ángulo (-1 a 1)."""
        return (self.angle - 90) / 90
    
    @value.setter
    def value(self, val):
        """Setter para ángulo (-1 a 1)."""
        self.angle = 90 + (val * 90)
        logger.debug(f"[MockServo] Ángulo: {self.angle}°")
    
    def min(self):
        self.value = -1
        logger.debug("[MockServo] Min (0°)")
    
    def mid(self):
        self.value = 0
        logger.debug("[MockServo] Mid (90°)")
    
    def max(self):
        self.value = 1
        logger.debug("[MockServo] Max (180°)")
    
    def cleanup(self):
        logger.debug("[MockServo] Cleanup")


class MockMotorL298N:
    """Mock Motor that logs movement instead of controlling GPIO."""
    
    def __init__(self, pin_in1, pin_in2, pin_ena, max_rpm=200):
        self.pin_in1 = pin_in1
        self.pin_in2 = pin_in2
        self.pin_ena = pin_ena
        self.max_rpm = max_rpm
        self.current_rpm = 0
        self.direction = "detenido"
        logger.debug(f"[MockMotorL298N] Inicializado (IN1:{pin_in1}, IN2:{pin_in2}, ENA:{pin_ena})")
    
    def mover(self, rpm, sentido="horario"):
        self.current_rpm = abs(rpm)
        self.direction = sentido
        logger.debug(f"[MockMotorL298N] Moviendo {sentido} a {self.current_rpm} RPM")
    
    def detener(self):
        self.current_rpm = 0
        self.direction = "detenido"
        logger.debug("[MockMotorL298N] Detenido")
    
    def cleanup(self):
        logger.debug("[MockMotorL298N] Cleanup")


class MockPicamera2:
    """Mock Picamera2 that returns dummy frames."""
    
    def __init__(self, size=(640, 480), format="RGB888", camera_num=0):
        self.size = size
        self.format = format
        self.camera_num = camera_num
        self.is_open = True
        logger.debug(f"[MockPicamera2] Inicializado (size:{size}, format:{format}, cam:{camera_num})")
        
        # Crear un frame dummy de numpy (RGB)
        try:
            import numpy as np
            self.dummy_frame = np.zeros((size[1], size[0], 3), dtype=np.uint8)
            # Rellenar con colores para que no sea completamente negro
            self.dummy_frame[:, :] = [50, 100, 150]  # BGR tone
        except ImportError:
            self.dummy_frame = None
            logger.warning("[MockPicamera2] numpy no disponible para generar frames dummy")
    
    def capture_array(self):
        """Return a dummy frame."""
        if self.dummy_frame is not None:
            import numpy as np
            return np.copy(self.dummy_frame)
        return None
    
    def start(self):
        self.is_open = True
        logger.debug("[MockPicamera2] Iniciado")
    
    def stop(self):
        self.is_open = False
        logger.debug("[MockPicamera2] Detenido")
    
    def close(self):
        self.is_open = False
        logger.debug("[MockPicamera2] Cerrado")
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()
