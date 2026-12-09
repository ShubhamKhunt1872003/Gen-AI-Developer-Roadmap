from dataclasses import dataclass

@dataclass
class SensorReading:
    sensor_name: str
    timestamp: float
    value: float
    unit: str

    @classmethod
    def from_dict(cls, data):
        return cls(
            sensor_name=data["sensor_name"],
            timestamp=data["timestamp"],
            value=data["value"],
            unit=data["unit"]
        )

dict_data = {
    "sensor_name": "Temperature Sensor",
    "timestamp": 1625247600.0,
    "value": 25.5,
    "unit": "Celsius"
}

sensor = SensorReading.from_dict(dict_data)
print(sensor)