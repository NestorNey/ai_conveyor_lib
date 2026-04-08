import cv2
from pydantic import BaseModel
from typing import Type, Dict, Any, get_args, get_origin
import inspect
import logging

from time import sleep

logger = logging.getLogger(__name__)

class Flow:
    name: str
    beautiful_name: str
    Options: Type[BaseModel] = BaseModel
    
    def __init__(self, flow_options: dict):
        """
        Inicializa el Flow con opciones que ya contienen instancias de dispositivos.
        """
        # 1. Segregamos para saber qué es qué
        simple_options, device_options = self._segregate_options(flow_options)
        
        # 2. UNIMOS AMBOS en un solo diccionario
        # Esto es lo que le faltaba a tu código anterior
        full_data = {**simple_options, **device_options}
        
        # 3. Ahora sí, validamos con Pydantic pasando TODO
        # Esto creará self.flow_options con los ints, floats Y los objetos
        self.flow_options = self.Options(**full_data)
        
        # Atributo para el streaming
        self.latest_jpeg = None
            
    @classmethod
    def get_options_model(cls) -> Dict[str, Any]:
        """
        Retorna el esquema de opciones.
        
        Para tipos simples: retorna el tipo
        Para dispositivos (Servo, Motor, etc): retorna el nombre de la clase como string
        
        Ejemplo:
        {
            "servo_turn_degrees": "int",
            "servo": "Servo",
            "motor": "MotorL298N",
            "camera": "Picamera2Wrapper"
        }
        """
        schema = {}
        
        # Obtener del modelo Pydantic - iterar directamente sin generar JSON schema
        if hasattr(cls, 'Options'):
            for field_name, field_info in cls.Options.model_fields.items():
                field_type = field_info.annotation
                
                # Si es un tipo simple, usar el nombre del tipo
                if cls._is_simple_type(field_type):
                    type_name = field_type.__name__ if hasattr(field_type, '__name__') else str(field_type) # type: ignore
                    schema[field_name] = type_name
                else:
                    # Si es un tipo complejo (Servo, Motor, etc), retornar el nombre de la clase
                    type_name = field_type.__name__ if hasattr(field_type, '__name__') else str(field_type) # type: ignore
                    schema[field_name] = type_name
        
        return schema
    
    @staticmethod
    def _is_simple_type(field_type) -> bool:
        """Verifica si un tipo es simple (int, str, bool, float)"""
        simple_types = (int, str, bool, float, type(None))
        
        # Verificar tipos directos
        if field_type in simple_types:
            return True
        
        # Verificar si es Optional de un tipo simple
        origin = get_origin(field_type)
        if origin is Union:
            args = get_args(field_type)
            return all(arg in simple_types for arg in args if arg is not type(None))
        
        return False
    
    @classmethod
    def _segregate_options(cls, flow_options: dict) -> tuple[dict, dict]:
        """
        Segrega las opciones en parámetros simples y dispositivos.
        """
        simple_options = {}
        device_options = {}
        
        if not hasattr(cls, 'Options'):
            return flow_options, {}
        
        for field_name, field_info in cls.Options.model_fields.items():
            if field_name not in flow_options:
                continue
            
            value = flow_options[field_name]
            field_type = field_info.annotation
            
            if cls._is_simple_type(field_type):
                simple_options[field_name] = value
            else:
                # Es un dispositivo
                device_options[field_name] = value
        
        return simple_options, device_options
    
    @staticmethod
    def instantiate_device(device_class, config: dict):
        """
        Instancia un dispositivo a partir de su clase y configuración.
        """
        try:
            logger.debug(f"[Flow.instantiate_device] Instanciando {device_class.__name__} con: {config}")
            if isinstance(config, dict):
                device = device_class(**config)
                logger.debug(f"[Flow.instantiate_device] ✅ {device_class.__name__} instanciado exitosamente")
                return device
            logger.debug(f"[Flow.instantiate_device] Config no es dict, retornando como está: {type(config)}")
            return config
        except Exception as e:
            logger.error(f"[Flow.instantiate_device] ❌ Error instanciando {device_class.__name__}: {str(e)}", exc_info=True)
            raise
    
    @staticmethod
    def convert_options_to_instances(flow_options: dict, device_map: Dict[str, Type]) -> dict:
        """
        Convierte parámetros de dispositivos en instancias reales.
        """
        try:
            logger.debug(f"[Flow.convert_options_to_instances] Iniciando conversión con device_map: {list(device_map.keys())}")
            converted = flow_options.copy()
            
            for key, value in converted.items():
                logger.debug(f"[Flow.convert_options_to_instances] Procesando '{key}': {type(value).__name__}")
                if isinstance(value, dict) and "dev_type" in value:
                    dev_type = value.pop("dev_type")  # Extrae y elimina dev_type
                    logger.debug(f"[Flow.convert_options_to_instances] Encontrado dev_type='{dev_type}' en '{key}'")
                    
                    if dev_type in device_map:
                        device_class = device_map[dev_type]
                        logger.debug(f"[Flow.convert_options_to_instances] Instanciando {dev_type} para '{key}'")
                        converted[key] = Flow.instantiate_device(device_class, value)
                        logger.debug(f"[Flow.convert_options_to_instances] ✅ '{key}' instanciado como {dev_type}")
                    else:
                        logger.warning(f"[Flow.convert_options_to_instances] ⚠️ dev_type '{dev_type}' no encontrado en device_map")
            
            logger.debug(f"[Flow.convert_options_to_instances] ✅ Conversión completada")
            return converted
        except Exception as e:
            logger.error(f"[Flow.convert_options_to_instances] ❌ Error en conversión: {str(e)}", exc_info=True)
            raise
    
    def run(self) -> bool:
        """Ejecuta el flujo. Retorna True si se detectó el componente azul, False si no."""
        raise NotImplementedError("El método run() debe ser implementado por cada flujo.")
            
    def stream(self):
        while True:
            # Si todavía no hay frame (ej. la cámara apenas está arrancando)
            if self.latest_jpeg is None:
                sleep(0.1)
                continue
                
            yield (b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n'
                b'Content-Length: ' + f'{len(self.latest_jpeg)}'.encode() + b'\r\n\r\n'
                + self.latest_jpeg + b'\r\n')
            sleep(0.04)
    
    def update_viewer(self, frame, quality=80):
        """
        Método utilitario para que los hijos actualicen la visualización.
        Convierte el frame de OpenCV a bytes JPEG.
        """
        if frame is not None:
            ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
            if ret:
                self.latest_jpeg = buffer.tobytes()
    
    def stop(self):
        """Detiene el flujo y libera recursos."""
        raise NotImplementedError("El método stop() debe ser implementado por cada flujo.")
    
    def convert_degrees_to_servo_value(self, degrees: float) -> float:
        """
        Si ahora tu servo gira más, tal vez 45° ya no sea el 1.0.
        Ajusta la división según lo que calibres con el script.
        """
        # Ejemplo: Si ahora 90° es el tope (1.0)
        return max(-1, min(1, degrees / 90))

# Para typing
from typing import Union
