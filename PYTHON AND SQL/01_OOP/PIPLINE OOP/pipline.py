
from agents import InjestionAgent, MappingAgent, ValidationAgent, Result, DATA1, MAPPING, EXPECTED
injestion = InjestionAgent()
mapping = MappingAgent()
validation = ValidationAgent()

ingested = injestion.run(DATA1)
if not ingested.ok:
    print("Ingestion failed:", ingested.errors)
else:
    feedback = None
    for attempt in range(1, 4):
        mapped = mapping.run(ingested.data, feedback)
        check = validation.run(mapped.data)
        if check.ok:
            print(f"Attempt {attempt}: passed", check.data)
            break
        print(f"Attempt {attempt}: failed", check.errors)
        feedback = check.errors