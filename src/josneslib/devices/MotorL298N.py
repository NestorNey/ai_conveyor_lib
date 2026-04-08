from gpiozero import PWMOutputDevice, OutputDevice

class MotorL298N:
    def __init__(self, pin_in1, pin_in2, pin_ena, max_rpm=400):
        self.max_rpm = max_rpm
        
        # En gpiozero definimos los pines de dirección y el de PWM
        self.in1 = OutputDevice(pin_in1)
        self.in2 = OutputDevice(pin_in2)
        self.pwm = PWMOutputDevice(pin_ena, frequency=100)

    def _set_speed_rpm(self, rpm):
        # PWMOutputDevice usa valores de 0.0 a 1.0
        value = abs(rpm) / self.max_rpm
        self.pwm.value = max(0.0, min(1.0, value))

    def mover(self, rpm, sentido="horario"):
        print(f"DEBUG FISICO: IN1={self.in1.pin}, IN2={self.in2.pin}, PWM={self.pwm.value}")
        if sentido == "horario":
            self.in1.on()
            self.in2.off()
        else:
            self.in1.off()
            self.in2.on()
        
        self._set_speed_rpm(rpm)

    def detener(self):
        self.in1.off()
        self.in2.off()
        self.pwm.value = 0

    def cleanup(self):
        self.detener()
        # Cerrar explícitamente cada pin para liberar recursos GPIO
        try:
            self.pwm.close()
        except Exception as e:
            print(f"Error cerrando pwm: {e}")
        try:
            self.in1.close()
        except Exception as e:
            print(f"Error cerrando in1: {e}")
        try:
            self.in2.close()
        except Exception as e:
            print(f"Error cerrando in2: {e}")
            
if __name__ == "__main__":
    from time import sleep
    
    # Ejemplo de uso
    motor = MotorL298N(pin_in1=17, pin_in2=27, pin_ena=13, max_rpm=400)
    motor.mover(rpm=120, sentido="horario")

    try:
        while True:
            sleep(1)
    except KeyboardInterrupt:
        motor.detener()
    finally:
        motor.cleanup()