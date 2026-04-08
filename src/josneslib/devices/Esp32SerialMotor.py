import serial

class Esp32SerialMotor:
    def __init__(self, pin_ena, pin_in1, pin_in2, max_rpm=400, port='/dev/ttyAMA0', baudrate=115200, **kwargs):
        # Intentamos conectar al puerto (usando el mismo que el servo)
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
        except Exception:
            self.ser = serial.Serial(port, baudrate, timeout=1)

        self.ena = pin_ena
        self.in1 = pin_in1
        self.in2 = pin_in2
        self.max_rpm = max_rpm

    def mover(self, rpm, sentido="horario"):
        # Velocidad de 0 a 100%
        speed = int((abs(rpm) / self.max_rpm) * 100)
        speed = max(0, min(100, speed))
        
        # Sentido: 0=horario, 1=antihorario
        mode = 0 if sentido == "horario" else 1
        
        # Formato de envío: [TIPO=1, P1=ENA, P2=IN1, P3=IN2, VAL=speed, EXTRA=mode]
        cmd = f"1,{self.ena},{self.in1},{self.in2},{speed},{mode}\n"
        self.ser.write(cmd.encode())

    def detener(self):
        # [TIPO=1, P1=ENA, P2=IN1, P3=IN2, VAL=0, EXTRA=2] -> 2 es Stop
        cmd = f"1,{self.ena},{self.in1},{self.in2},0,2\n"
        self.ser.write(cmd.encode())

    def close(self):
        self.detener()
        # No cerramos el puerto aquí por si el Servo lo sigue usando
        
if __name__ == "__main__":
    import time

    # --- CONFIGURACIÓN DE PINES (Ajusta según tu L298N o Driver) ---
    # Ejemplo común: ENA=13, IN1=12, IN2=14
    MOTOR_ENA = 21
    MOTOR_IN1 = 22
    MOTOR_IN2 = 23
    MAX_RPM = 400

    print("--- Iniciando Test de Motor DC via ESP32 ---")
    test_motor = Esp32SerialMotor(pin_ena=MOTOR_ENA, pin_in1=MOTOR_IN1, pin_in2=MOTOR_IN2, max_rpm=MAX_RPM)

    try:
        # 1. Prueba de sentido horario (Forward)
        print("\n[1/4] Sentido Horario - Velocidad 50%")
        test_motor.mover(rpm=200, sentido="horario")
        time.sleep(2)

        print("[2/4] Sentido Horario - Velocidad Máxima (100%)")
        test_motor.mover(rpm=400, sentido="horario")
        time.sleep(2)

        # 2. Frenado intermedio
        print("Frenando...")
        test_motor.detener()
        time.sleep(1)

        # 3. Prueba de sentido antihorario (Backward)
        print("\n[3/4] Sentido Antihorario - Velocidad 75%")
        test_motor.mover(rpm=300, sentido="antihorario")
        time.sleep(2)

        # 4. Rampa de velocidad (Aceleración suave)
        print("\n[4/4] Probando rampa de aceleración...")
        for r in range(0, MAX_RPM + 1, 50):
            print(f"RPM: {r}")
            test_motor.mover(rpm=r, sentido="horario")
            time.sleep(0.3)

        print("\nTest terminado con éxito. Deteniendo motor.")
        test_motor.detener()

    except KeyboardInterrupt:
        print("\nTest cancelado por el usuario. Deteniendo de emergencia...")
        test_motor.detener()
    except Exception as e:
        print(f"\nError durante el test: {e}")
    finally:
        # Cerramos el puerto si es necesario
        # test_motor.close()
        pass