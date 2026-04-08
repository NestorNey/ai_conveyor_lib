from smbus2 import SMBus

class PicoI2CMotor:
    def __init__(self, pin_ena, pin_in1, pin_in2, max_rpm=400, address=65, bus=1, **kwargs):
        self.address = address
        self.bus = SMBus(bus)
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
        
        # [TIPO=1, P1=ENA, P2=IN1, P3=IN2, VAL=speed, EXTRA=mode]
        self.bus.write_i2c_block_data(self.address, 1, [self.ena, self.in1, self.in2, speed, mode])

    def detener(self):
        # [TIPO=1, P1=ENA, P2=IN1, P3=IN2, VAL=0, EXTRA=2] -> 2 es Stop
        self.bus.write_i2c_block_data(self.address, 1, [self.ena, self.in1, self.in2, 0, 2])

    def close(self):
        self.detener()
        self.bus.close()