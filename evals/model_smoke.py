from backend.extraction import extract
from backend.live import extract_with_claude
from backend.store import AppError


def main():
    note = "Saturday afternoons only. Spanish if possible."
    try:
        result = extract_with_claude(note, None, extract(note, "smoke", "2026-12-18"))
    except AppError as failure:
        print(f"Claude smoke did not pass: {failure.code}")
        return 1
    expected = {("window", "saturday_afternoon", "must"), ("language", "es", "prefer")}
    actual = {(item.key, item.value, item.strength) for item in result.proposals}
    if not result.unsupported and result.unresolved is None and actual == expected:
        print("Claude smoke passed: one structured response, two verified fields.")
        return 0
    print("Claude smoke did not pass: fields differed from the fictional ground truth.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
