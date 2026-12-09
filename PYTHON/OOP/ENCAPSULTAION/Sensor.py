from SensorReading import SensorReading


class Sensor:
    def __init__(self, name, min_value, max_value):
        self.name = name
        self.min_value = min_value
        self.max_value = max_value
        self.readings = []

    def add_reading(self, reading):
        if self.min_value <= reading.value <= self.max_value:
            self.readings.append(reading)
        else:
            raise ValueError(
                f"Reading value {reading.value} is out of range "
                f"for sensor {self.name}"
            )

    def __repr__(self):
        sorted_readings = sorted(
            self.readings,
            key=lambda r: r.timestamp
        )

        return (
            f"Sensor(name={self.name}, "
            f"min_value={self.min_value}, "
            f"max_value={self.max_value}, "
            f"readings={sorted_readings})"
        )


SR3 = SensorReading("Temperature Sensor 3", 1625247600.0, 25.5, "Celsius")
SR2 = SensorReading("Temperature Sensor 2", 1625247660.0, 26.0, "Celsius")
SR1 = SensorReading("Temperature Sensor 1", 1625247720.0, 27.5, "Celsius")

s1 = Sensor("Temperature Sensor", -40, 125)

s1.add_reading(SR1)
s1.add_reading(SR2)
s1.add_reading(SR3)

print(s1)