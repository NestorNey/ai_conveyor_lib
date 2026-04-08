from smbus2 import SMBus

class PicoI2CServo:
    def __init__(self, pin, address=65, bus=1, min_pulse_width=0.0005, max_pulse_width=0.0025, **kwargs):
        self.address = address
        self.bus = SMBus(bus)
        self.pin = pin
        # Cámbialos aquí para que el script de Flow no truene
        self.min_pulse_width = min_pulse_width 
        self.max_pulse_width = max_pulse_width
        self._v = 0.0

    @property
    def value(self): return self._v

    @value.setter
    def value(self, val):
        self._v = val
        if val is None:
            self.bus.write_i2c_block_data(self.address, 0, [self.pin, 0, 0, 255, 0])
            return

        val = max(-1.0, min(1.0, val))
        # Usamos los nombres actualizados
        pulse_s = self.min_pulse_width + ((val + 1.0) / 2.0) * (self.max_pulse_width - self.min_pulse_width)
        pulse_to_send = int((pulse_s * 1_000_000) / 10)
        self.bus.write_i2c_block_data(self.address, 0, [self.pin, 0, 0, pulse_to_send, 0])