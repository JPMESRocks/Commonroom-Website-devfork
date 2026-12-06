"""Group short, public check-in answers for the weekly word cloud."""

from collections import Counter, defaultdict
from difflib import SequenceMatcher
from math import log2
import re
import unicodedata


# These aliases cover common student answers without guessing at every meaning.
TOPICS = (
    ("Exercise sheets", r"\b(?:exercise sheets?|problem sets?|homework|assignments?|übungsseri(?:e|en)|uebungsseri(?:e|en))\b"),
    ("Lectures", r"\b(?:lectures?|lecture recordings?|recorded lectures?|vorlesungen?|vorlesungsvideos?)\b"),
    ("Group work", r"\b(?:group (?:work|projects?|assignments?)|team (?:work|projects?|members?)|teammates?|gruppen(?:arbeit|projekt))\b"),
    ("Exam prep", r"\b(?:exams?|exam prep|revision|prüfungen?|pruefungen?|prüfungsvorbereitung|pruefungsvorbereitung)\b"),
    ("Finding a study spot", r"\b(?:study spots?|study spaces?|library seats?|lernplätze?|lernplaetze?|bib(?:liothek)?platz)\b"),
)


def _normalized(answer):
    folded = unicodedata.normalize("NFKC", answer).casefold()
    return " ".join(re.findall(r"\w+", folded))


def _topic(answer):
    matches = [label for label, pattern in TOPICS if re.search(pattern, answer, re.IGNORECASE)]
    return matches[0] if len(matches) == 1 else None


def group_checkin_answers(answers):
    """Return visible bubbles; every original answer remains available separately."""
    groups = []
    topics = {}
    exact = {}
    fuzzy = defaultdict(list)
    for answer in answers:
        key = _normalized(answer)
        topic = _topic(answer)
        group = topics.get(topic) if topic else exact.get(key)
        if group is None and not topic and len(key) >= 6:
            group = next(
                (item for item in fuzzy[key[:2]]
                 if abs(len(key) - len(item["key"])) <= 4
                 and SequenceMatcher(None, key, item["key"], autojunk=False).ratio() >= 0.88),
                None,
            )
        if group is None:
            group = {"topic": topic, "key": key, "answers": []}
            groups.append(group)
            if topic:
                topics[topic] = group
            elif len(key) >= 6:
                fuzzy[key[:2]].append(group)
        if not topic:
            exact[key] = group
        group["answers"].append(answer)

    result = []
    for group in groups:
        variants = Counter(group["answers"])
        count = len(group["answers"])
        label = group["topic"] or variants.most_common(1)[0][0]
        result.append({
            "label": label,
            "count": count,
            "font_size": min(34, 16 + round(5 * log2(count))),
        })
    return sorted(result, key=lambda item: (-item["count"], item["label"].casefold()))
