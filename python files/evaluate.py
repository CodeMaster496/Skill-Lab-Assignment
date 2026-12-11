import csv
from pathlib import Path
from triage import classify, mode

if __name__ == "__main__":
    print("Evaluating", mode())
    with (Path(__file__).resolve().parents[1] / "evaluation.csv").open(encoding="utf-8") as f:
        cases = list(csv.DictReader(f))
    scores = {"category": 0, "priority": 0}
    for row in cases:
        result = classify(row["ticket_text"])
        for key in scores:
            actual = getattr(result, key)
            if actual == row[key]:
                scores[key] += 1
            else:
                print(row["ticket_text"], key, "expected", row[key], "got", actual)
    for key, count in scores.items():
        print(f"{key}: {count}/{len(cases)} ({count/len(cases):.0%})")
