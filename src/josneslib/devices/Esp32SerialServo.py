import serial

class Esp32SerialServo:
    def __init__(self, pin, port='/dev/ttyAMA0', baudrate=115200, min_pulse_width=0.0005, max_pulse_width=0.0025, **kwargs):
        # Inicializamos la conexión Serial (Singleton-ish para no reabrir el puerto)
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
        except Exception as e:
            # Si el puerto ya está abierto por otra instancia, lo capturamos
            print(f"Nota: Conectando al puerto {port}...")
            self.ser = serial.Serial(port, baudrate, timeout=1)
            
        self.pin = pin
        self.min_pulse_width = min_pulse_width 
        self.max_pulse_width = max_pulse_width
        self._v = 0.0

    @property
    def value(self): 
        return self._v

    @value.setter
    def value(self, val):
        self._v = val
        
        # Caso de seguridad / Desactivar
        if val is None:
            # Enviamos TIPO=0 (Servo), PIN, 0, 0, VAL=255 (comando de stop), EXTRA=0
            cmd = f"0,{self.pin},0,0,255,0\n"
            self.ser.write(cmd.encode())
            return

        # Clamp de seguridad -1.0 a 1.0
        val = max(-1.0, min(1.0, val))
        
        # Cálculo del pulso en segundos
        pulse_s = self.min_pulse_width + ((val + 1.0) / 2.0) * (self.max_pulse_width - self.min_pulse_width)
        
        # Conversión a unidades de 10us (como en tu código original)
        pulse_to_send = int((pulse_s * 1_000_000) / 10)
        
        # Enviamos por Serial: tipo,p1,p2,p3,val,extra
        # Mantenemos el formato de bloque: [pin, 0, 0, pulse_to_send, 0]
        cmd = f"0,{self.pin},0,0,{pulse_to_send},0\n"
        self.ser.write(cmd.encode())

    def close(self):
        self.ser.close()
        
if __name__ == "__main__":
    import time
    
    # --- CONFIGURACIÓN DE PRUEBA ---
    PIN_SERVO = 19  # <--- Cambia esto al pin que estés usando
    test_servo = Esp32SerialServo(pin=PIN_SERVO, min_pulse_width=0.0005, max_pulse_width=0.0025)
    
    try:
        print(f"Iniciando test de Servo en Pin {PIN_SERVO}...")
        
        print("Moviendo a un extremo (-1.0)")
        test_servo.value = -1.0
        time.sleep(1.5)
        
        print("Moviendo al centro (-0.5)")
        test_servo.value = -0.5
        time.sleep(1.5)
        
        # print("Moviendo al otro extremo (1.0)")
        # test_servo.value = 1.0
        # time.sleep(1.5)
        
        # print("Barrido suave...")
        # for i in range(-10, 11):
        #     val = i / 10.0
        #     test_servo.value = val
        #     time.sleep(0.1)
            
        print("Desactivando servo (None)")
        test_servo.value = None
        
        print("Test terminado con éxito.")

    except KeyboardInterrupt:
        print("\nPrueba cancelada por el usuario.")
        test_servo.value = None
    except Exception as e:
        print(f"Error en el test: {e}")