import json
from pathlib import Path

FIELDS = ["title", "company", "location", "skills"]

SAME = {"rest": "rest apis"}  # other name -> our name

def clean(skills):
    result = set()
    for skill in skills:
        skill = skill.lower().strip()
        result.add(SAME.get(skill, skill))
    return result

def read_json(filename):
    return json.loads(Path(filename).read_text(encoding="utf-8"))


def score(jobs, answer):
    counts = {field: 0 for field in FIELDS}
    wrong = []

    for name, correct in answer.items():
        job = jobs.get(name, {})
        for field in FIELDS:
            expected = correct[field]
            got = job.get(field)
            if field == "skills":
                correct_answer = clean(expected) == clean(got or [])
            else:
                correct_answer = expected == got

            if correct_answer:
                counts[field] += 1
            else:
                wrong.append(f"WRONG {name} {field}: expected {expected}, got {got}")

    return counts, wrong


answer = read_json("labels.json")
before_counts, before_wrong = score(read_json("before.json"), answer)
after_counts, after_wrong = score(read_json("after.json"), answer)

total = len(answer)

print(f"{'':<10}{'before':<8}after")
for field in FIELDS:
    before_score = f"{before_counts[field]}/{total}"
    after_score = f"{after_counts[field]}/{total}"
    print(f"{field:<10}{before_score:<8}{after_score}")

print("\nBEFORE")
for line in before_wrong:
    print(line)

print("\nAFTER")
for line in after_wrong:
    print(line)
