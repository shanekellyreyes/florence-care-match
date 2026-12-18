import json
from datetime import date
from pathlib import Path

from .contracts import Fact, Groups, Match, Reason


AS_OF = date(2026, 12, 18)
REQUIRED = ("area", "age_years", "window")
LABELS = {
    "northbank": "Northbank",
    "cedar_hill": "Cedar Hill",
    "weekday_evening": "weekday evenings",
    "saturday_afternoon": "Saturday afternoons",
    "sunday_afternoon": "Sunday afternoons",
    "en": "English",
    "es": "Spanish",
}
FIELDS = ("area", "age_years", "window", "language")
CATALOG = json.loads((Path(__file__).parent / "data" / "caregivers.json").read_text())


def rank(facts: list[Fact], catalog: list[dict] = CATALOG) -> Groups:
    criteria = {fact.key: fact for fact in facts}
    if any(key not in criteria for key in REQUIRED):
        return Groups(state="need_details", documented=[], verify=[])

    documented = []
    verify = []
    for row in catalog:
        record_matches = {
            "area": contains(row["areas"], criteria["area"].value),
            "age_years": in_age_range(row, criteria["age_years"].value),
            "window": contains(row["windows"], criteria["window"].value),
        }
        if "language" in criteria:
            record_matches["language"] = contains(row["languages"], criteria["language"].value)
        if any(result is False and criteria[key].strength == "must"
               for key, result in record_matches.items()):
            continue

        age = (AS_OF - date.fromisoformat(row["checked_on"])).days
        stale = age < 0 or age > 90
        reasons = []
        checks = []
        unknown_required = 0
        matched_preferences = 0
        for key, result in record_matches.items():
            fact = criteria[key]
            value = LABELS.get(fact.value, str(fact.value))
            description = {
                "area": f"Covers {value}",
                "age_years": f"Roster includes age {value}",
                "window": f"Lists {value}",
                "language": f"Lists {value}",
            }[key]
            if result is True and not stale:
                reasons.append(Reason(text=description, fact_id=fact.id))
                matched_preferences += fact.strength == "prefer"
            elif result is None or stale and result:
                if fact.strength == "must":
                    unknown_required += 1
                checks.append(Reason(
                    text=f"Confirm {value}. The roster {'entry is out of date' if result else 'has no entry for this detail'}.",
                    fact_id=fact.id,
                ))
            elif fact.strength == "prefer":
                checks.append(Reason(text=f"Roster does not list your preference for {value}.", fact_id=fact.id))

        match = Match(
            provider_id=row["id"],
            name=row["name"],
            checked_on=row["checked_on"],
            source_id=f"roster:{row['id']}",
            source_label=row["source_label"],
            reasons=reasons,
            checks=checks,
        )
        group = verify if unknown_required else documented
        group.append(((unknown_required, -matched_preferences, row["id"]), match))

    return Groups(
        state="ready",
        documented=[match for _, match in sorted(documented)],
        verify=[match for _, match in sorted(verify)],
    )


def contains(choices: list[str] | None, value: str | int | None) -> bool | None:
    return None if choices is None else value in choices


def in_age_range(row: dict, age: int) -> bool | None:
    low, high = row["min_age"], row["max_age"]
    if low is not None and age < low or high is not None and age > high:
        return False
    return None if low is None or high is None else True
