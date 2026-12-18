from dataclasses import dataclass, field
from abc import ABC, abstractmethod

MAPPING = {
    "WAFER_ID": "hasWaferID",
    "STAGE_ROTATION": "hasRotationSpeed",
    "USAGE_OF_DRESSER": "hasUsageCount",   # wrong on purpose
}

EXPECTED = {
    "WAFER_ID": "hasWaferID",
    "STAGE_ROTATION": "hasRotationSpeed",
    "USAGE_OF_DRESSER": "hasUsageTime",    # correct
}

DATA1 = {
    "WAFER_ID": " 3 ", 
    "STAGE_ROTATION": "120.5", 
    "USAGE_OF_DRESSER": "154.3"
}

def convert(value):
    if not isinstance(value, str):
        return value
    value = value.strip()
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value

@dataclass
class Result:
    ok: bool
    data: dict | None = None
    errors: list = field(default_factory=list)

class Agent(ABC):
    @abstractmethod
    def run(self, data, feedback=None) -> Result:
        pass

class InjestionAgent(Agent):
    #stripe data like "" to integer
    def run(self, data, feedback=None) -> Result:
        try:
            # Example of processing data: converting string numbers to integers
            processed_data = {k: convert(v) for k, v in data.items()}
            return Result(ok=True, data=processed_data)
        except Exception as e:
            return Result(ok=False, errors=[str(e)])

class MappingAgent(Agent):
    def run(self, data, feedback=None) -> Result:
        try:
            corrections = {}
            for error in (feedback or []):
                field_name, label = error.split(": expected ")
                corrections[field_name] = label

            mapped = {}
            for k, v in data.items():
                prop = corrections.get(k, MAPPING.get(k, k))
                mapped[k] = (prop, v)
            return Result(ok=True, data=mapped)
        except Exception as e:
            return Result(ok=False, errors=[str(e)])

class ValidationAgent(Agent):
    def run(self, data, feedback=None) -> Result:
        try:
            errors = []
            for field_name, expected_prop in EXPECTED.items():
                if field_name in data and data[field_name][0] != expected_prop:
                    errors.append(f"{field_name}: expected {expected_prop}")
            if errors:
                return Result(ok=False, errors=errors)
            return Result(ok=True, data=data)
        except Exception as e:
            return Result(ok=False, errors=[str(e)])
        


