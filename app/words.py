"""German word list organized by phonetic challenge for Chinese-L1 learners."""

from typing import TypedDict


class WordEntry(TypedDict):
    word: str
    hint: str  # pronunciation hint shown to learner
    category: str


WORD_LIST: list[WordEntry] = [
    # --- Umlauts ---
    {"word": "Müde", "hint": "Lippen runden wie bei 'u', aber 'i' sagen", "category": "Umlaute"},
    {"word": "Schön", "hint": "Lippen runden wie bei 'o', aber 'e' sagen", "category": "Umlaute"},
    {"word": "Äpfel", "hint": "Wie ein offenes 'e'", "category": "Umlaute"},
    {"word": "Übung", "hint": "Lippen runden, langer ü-Laut", "category": "Umlaute"},
    {"word": "Hören", "hint": "ö wie in schön, r-Laut im Hals", "category": "Umlaute"},
    {"word": "Küche", "hint": "ü-Laut + ch wie in 'ich'", "category": "Umlaute"},
    # --- R-Laut (uvular) ---
    {"word": "Richtig", "hint": "R im Hals gerollt, ch wie in 'ich'", "category": "R-Laut"},
    {"word": "Straße", "hint": "str-Anlaut, langes aa-ß", "category": "R-Laut"},
    {"word": "Brot", "hint": "R im Hals, langes o", "category": "R-Laut"},
    {"word": "Reisen", "hint": "R am Wortanfang, ei-Diphthong", "category": "R-Laut"},
    {"word": "Frühling", "hint": "fr-Anlaut + ü-Umlaut", "category": "R-Laut"},
    # --- CH-Laute ---
    {"word": "Ich", "hint": "ch wie ein leises Zischen (ich-Laut)", "category": "CH-Laute"},
    {"word": "Buch", "hint": "ch hinten im Hals (ach-Laut)", "category": "CH-Laute"},
    {"word": "Milch", "hint": "ich-Laut nach i", "category": "CH-Laute"},
    {"word": "Kochen", "hint": "ach-Laut nach o", "category": "CH-Laute"},
    {"word": "Mädchen", "hint": "ä + ich-Laut", "category": "CH-Laute"},
    # --- Konsonantencluster ---
    {"word": "Sprechen", "hint": "spr-Anlaut, dann e + ch", "category": "Cluster"},
    {"word": "Schreiben", "hint": "schr-Anlaut, ei-Diphthong", "category": "Cluster"},
    {"word": "Frühstück", "hint": "fr + ü + st + ck", "category": "Cluster"},
    {"word": "Schlüssel", "hint": "schl-Anlaut + ü-Umlaut", "category": "Cluster"},
    {"word": "Zweck", "hint": "zw-Anlaut, kurzes e", "category": "Cluster"},
    # --- Lange vs. kurze Vokale ---
    {"word": "Beten", "hint": "langes ee", "category": "Vokallänge"},
    {"word": "Betten", "hint": "kurzes e (Doppel-t = kurz!)", "category": "Vokallänge"},
    {"word": "Miete", "hint": "langes ie", "category": "Vokallänge"},
    {"word": "Mitte", "hint": "kurzes i", "category": "Vokallänge"},
    {"word": "Ofen", "hint": "langes o", "category": "Vokallänge"},
    {"word": "Offen", "hint": "kurzes o", "category": "Vokallänge"},
    # --- Diphthonge ---
    {"word": "Eile", "hint": "ei wie in 'Eis'", "category": "Diphthonge"},
    {"word": "Heute", "hint": "eu/äu wie 'oi'", "category": "Diphthonge"},
    {"word": "Auge", "hint": "au-Diphthong", "category": "Diphthonge"},
    {"word": "Bäume", "hint": "äu wie eu, + ä-Umlaut", "category": "Diphthonge"},
    # --- W und V ---
    {"word": "Wasser", "hint": "W klingt wie englisches V", "category": "W/V"},
    {"word": "Vogel", "hint": "V klingt wie F (Ausnahme)", "category": "W/V"},
    {"word": "Welt", "hint": "W = weiches V", "category": "W/V"},
    {"word": "Vater", "hint": "V klingt wie F", "category": "W/V"},
]


def get_words_by_category(category: str) -> list[WordEntry]:
    """Return all words belonging to a given category."""
    return [w for w in WORD_LIST if w["category"] == category]


def get_categories() -> list[str]:
    """Return sorted list of unique categories."""
    return sorted({w["category"] for w in WORD_LIST})
