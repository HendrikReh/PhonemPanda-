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
    # --- Pflege (Fachbegriffe) ---
    {"word": "Pflegeplanung", "hint": "Pf-Anlaut + langes e", "category": "Pflege"},
    {"word": "Anamnese", "hint": "Betonung auf 3. Silbe: Ana-MNE-se", "category": "Pflege"},
    {"word": "Vitalzeichen", "hint": "V wie F, Betonung auf Vi-TAL", "category": "Pflege"},
    {"word": "Medikamentengabe", "hint": "Betonung auf -MEN-, langes a in Gabe", "category": "Pflege"},
    {"word": "Wundversorgung", "hint": "W = weiches V, kurzes u", "category": "Pflege"},
    {"word": "Dekubitusprophylaxe", "hint": "De-KU-bi-tus-pro-phy-LA-xe", "category": "Pflege"},
    {"word": "Mobilisation", "hint": "Betonung auf -SA-tion", "category": "Pflege"},
    {"word": "Grundpflege", "hint": "nd-Cluster + Pf-Anlaut", "category": "Pflege"},
    {"word": "Behandlungspflege", "hint": "Be-HAND-lungs-pfle-ge", "category": "Pflege"},
    {"word": "Pflegedokumentation", "hint": "Pf-Anlaut + Betonung auf -TA-tion", "category": "Pflege"},
    {"word": "Übergabe", "hint": "ü-Umlaut + langes a", "category": "Pflege"},
    {"word": "Pflegevisite", "hint": "Pf-Anlaut, V wie W in Visite", "category": "Pflege"},
    {"word": "Schmerzmanagement", "hint": "schm-Cluster + kurzes e", "category": "Pflege"},
    {"word": "Infusion", "hint": "Betonung auf -FU-sion", "category": "Pflege"},
    {"word": "Katheter", "hint": "Betonung auf KA-, th wie t", "category": "Pflege"},
    {"word": "Sturzprophylaxe", "hint": "st-Anlaut + pro-phy-LA-xe", "category": "Pflege"},
    {"word": "Hygieneplan", "hint": "Hy-gi-E-ne, langes e", "category": "Pflege"},
    {"word": "Isolation", "hint": "I-so-la-TION", "category": "Pflege"},
    {"word": "Ernährungssonde", "hint": "ä-Umlaut + ngs-Cluster", "category": "Pflege"},
    {"word": "Flüssigkeitsbilanz", "hint": "ü-Umlaut + ss + Bilanz", "category": "Pflege"},
    {"word": "Lagerung", "hint": "langes a, -ung Endung", "category": "Pflege"},
    {"word": "Reanimation", "hint": "Re-a-ni-ma-TION", "category": "Pflege"},
    {"word": "Palliativpflege", "hint": "Pa-lli-a-TIV + Pf-Anlaut", "category": "Pflege"},
    {"word": "Angehörigengespräch", "hint": "ö-Umlaut + ä-Umlaut + ch-Laut", "category": "Pflege"},
    {"word": "Frühförderung", "hint": "ü-Umlaut + ö-Umlaut", "category": "Pflege"},
    {"word": "Entwicklungsbeobachtung", "hint": "Ent-WICK-lungs-be-OB-ach-tung", "category": "Pflege"},
    {"word": "Stillberatung", "hint": "st-Anlaut + ll-Dopplung", "category": "Pflege"},
    {"word": "Basale Stimulation", "hint": "ba-SA-le Sti-mu-la-TION", "category": "Pflege"},
    {"word": "Demenzbetreuung", "hint": "De-MENZ + Be-TREU-ung", "category": "Pflege"},
    {"word": "Aktivierende Pflege", "hint": "ak-ti-VI-ren-de + Pf-Anlaut", "category": "Pflege"},
    {"word": "Pädiatrie", "hint": "ä-Umlaut, Betonung auf -TRIE", "category": "Pflege"},
    {"word": "Psychiatrie", "hint": "Psy- wie Psü-, Betonung auf -TRIE", "category": "Pflege"},
]


def get_words_by_category(category: str) -> list[WordEntry]:
    """Return all words belonging to a given category."""
    return [w for w in WORD_LIST if w["category"] == category]


def get_categories() -> list[str]:
    """Return sorted list of unique categories."""
    return sorted({w["category"] for w in WORD_LIST})
