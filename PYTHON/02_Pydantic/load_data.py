from model import JobApplicationCreate
from pydantic import TypeAdapter, ValidationError
import json

adapter = TypeAdapter(list[JobApplicationCreate])

with open("applications.json", "r") as file:
    applications = json.load(file)

try:
    applications = adapter.validate_json(json.dumps(applications))
except ValidationError as e:
    print("Validation error:", e.errors())