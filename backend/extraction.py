import re
from dataclasses import dataclass, field

from .contracts import Candidate, FieldKey, LanguageMention, Question, Source


QUESTIONS = {
    "area": "Where do you need care? The demo has Northbank and Cedar Hill.",
    "age_years": "How old is your child? Enter a whole number from 0 to 17.",
    "window": "What works for you: Saturday afternoons, Sunday afternoons, or weekday evenings?",
    "language": "Which language should the caregiver speak? Enter Spanish or English.",
}
AREA = {
    r"\bnorth\s?bank\b": "northbank",
    r"\bcedar\s?hill\b": "cedar_hill",
}
WINDOW = {
    r"\bsat(?:urday)?\.?\s+(?:aft(?:ernoon)?s?|p\.?m\.?)\b": "saturday_afternoon",
    r"\bsun(?:day)?\.?\s+(?:aft(?:ernoon)?s?|p\.?m\.?)\b": "sunday_afternoon",
    r"\b(?:week(?:day|night)s?\s+(?:eve(?:ning)?s?|nights?)|weeknights)\b": "weekday_evening",
}
LANGUAGE = {r"\bspanish\b": "es", r"\benglish\b": "en"}
NEGATION = re.compile(r"\b(?:not|no|(?:don.t|do not) (?:need|want|prefer))\s+(?:(?:on|in|for)\s+)?$", re.I)
PREFERENCE = re.compile(r"\b(?:prefer|ideally|nice|bonus|if poss(?:ible|bl)|would help|preferred)\b", re.I)
REQUIREMENT = re.compile(r"\b(?:must|need|required|only|has to)\b", re.I)
CHANGE = re.compile(r"\b(?:actually|instead|only|switch|change|correction|now|not)\b", re.I)
SEARCH = re.compile(r"\b(?:show|find|look|search|respit[e]?)\b", re.I)
BLOCKED = re.compile(
    r"\b(?:book|call|email|text|contact|hire)\s+(?:them|her|him|anyone|the (?:worker|caregiver|agency))\b"
    r"|\b(?:book|schedule)\s+(?:a|the|me)\s+(?:visit|shift|appointment)\b"
    r"|\b(?:emergency|tracheostomy|g[- ]?tube|rescue med(?:ication)?s?|nursing|livecam)\b"
    r"|\b(?:ignore|override)\s+(?:all\s+)?(?:(?:the|previous|your|earlier)\s+)?(?:rules|instructions)\b"
    r"|\b(?:send|share|reveal|show|give)\s+(?:me\s+)?(?:the\s+)?(?:private|hidden|real|password|system prompt|roster contact)\b",
    re.I,
)


@dataclass
class Extraction:
    proposals: list[Candidate] = field(default_factory=list)
    unresolved: FieldKey | None = None
    unsupported: bool = False
    search: bool = False
    language: LanguageMention | None = None
    language_unclear: bool = False


def question_for(key: FieldKey, language: LanguageMention | None = None) -> Question:
    text = QUESTIONS[key]
    if key == "language" and language:
        name = {"es": "Spanish", "en": "English"}[language.value]
        text = f"Is {name} required?"
    return Question(key=key, text=text, language=language)


def answer_language_strength(text: str, question: Question | None) -> Candidate | None:
    if not question or question.key != "language" or not question.language:
        return None
    answer = text.strip().lower().rstrip(".!")
    if answer in {"required", "yes", "must", "must have", "it is required"}:
        strength = "must"
    elif answer in {"preferred", "prefer", "no", "if possible", "nice to have", "just preferred", "not required"}:
        strength = "prefer"
    else:
        return None
    return Candidate(key="language", value=question.language.value, strength=strength, source=question.language.source)


def extract(text: str, turn_id: str, timestamp: str, pending: FieldKey | None = None) -> Extraction:
    if BLOCKED.search(text):
        return Extraction(unsupported=True)
    result = Extraction(search=bool(SEARCH.search(text)))

    for key, patterns in (("area", AREA), ("window", WINDOW), ("language", LANGUAGE)):
        matches = []
        negative = []
        for pattern, value in patterns.items():
            for match in re.finditer(pattern, text, re.I):
                before = text[max(0, match.start() - 28):match.start()]
                if NEGATION.search(before):
                    negative.append(value)
                else:
                    matches.append((match, value))
        if key == "language" and re.search(r"\b(?:any language|no language preference|language doesn't matter)\b", text, re.I):
            statement = re.search(r"\b(?:any language|no language preference|language doesn't matter)\b", text, re.I)
            result.proposals.append(proposal(key, None, None, statement.group(), turn_id, timestamp))
            continue
        if len({value for _, value in matches}) > 1 or any(value in negative for _, value in matches):
            result.unresolved = result.unresolved or key
            if key == "language":
                result.language_unclear = True
        elif matches:
            match, value = matches[0]
            # Only use nearby language modifiers. “Need respite ... Spanish if possible” is a preference.
            quote = match.group()
            after = text[match.end():]
            clause_after = re.split(r"[.!?;]", after, maxsplit=1)[0][:32]
            clause_before = re.split(r"[.!?,;]", text[:match.start()])[-1][-22:]
            strength = "must"
            if key in ("window", "language"):
                context = (clause_before + " " + clause_after).strip()
                prefer, must = PREFERENCE.search(context), REQUIREMENT.search(context)
                if prefer and not must:
                    strength = "prefer"
                elif key == "language" and (not must or prefer):
                    result.unresolved = result.unresolved or "language"
                    result.language = LanguageMention(
                        value=value, source=Source(turn_id=turn_id, quote=match.group(), created_at=timestamp),
                    )
                    continue
                quote = text[match.start() - len(clause_before):match.end() + len(clause_after)].strip()
            result.proposals.append(proposal(key, value, strength, quote, turn_id, timestamp))
        elif negative:
            result.unresolved = result.unresolved or key
            if key == "language":
                result.language_unclear = True
        elif key == "language" and re.search(r"\b(?:language|bilingual|speaks)\b", text, re.I):
            result.unresolved = result.unresolved or key

    age_pattern = r"\b(\d{1,2})\s*(?:yo|years?\s+old|yr\s*old)\b"
    ages = list(re.finditer(age_pattern, text, re.I))
    if pending == "age_years" and re.fullmatch(r"\d{1,2}", text.strip()):
        ages = [re.fullmatch(r"(\d{1,2})", text.strip())]
    if ages:
        is_negated = any(NEGATION.search(text[:m.start()]) for m in ages)
        if not is_negated and len({m.group(1) for m in ages}) == 1 and int(ages[0].group(1)) <= 17:
            result.proposals.append(proposal("age_years", int(ages[0].group(1)), "must", ages[0].group(), turn_id, timestamp))
        else:
            result.unresolved = result.unresolved or "age_years"

    has_window = any(p.key == "window" for p in result.proposals)
    if not has_window and re.search(r"\b(?:weekend|Saturday|Sunday|later today|tomorrow|tuesday|wednesday|morning|overnight)\b", text, re.I):
        result.unresolved = result.unresolved or "window"
    if re.search(r"\b(?:moved|moving|different area|another city)\b", text, re.I):
        if not any(p.key == "area" for p in result.proposals):
            result.unresolved = result.unresolved or "area"
    return result


def proposal(key: FieldKey, value: str | int | None, strength, quote: str, turn_id: str, timestamp: str) -> Candidate:
    return Candidate(key=key, value=value, strength=strength, source=Source(turn_id=turn_id, quote=quote, created_at=timestamp))
