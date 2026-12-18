"""Teoria em temperamento igual. Cada grau preserva a letra da nota."""
from unicodedata import normalize

LETTERS = "CDEFGAB"
NATURAL = (0, 2, 4, 5, 7, 9, 11)
SOLFEGE = dict(zip(("do", "re", "mi", "fa", "sol", "la", "si"), LETTERS))
MODES = {
    "jônio": (0, 2, 4, 5, 7, 9, 11),
    "dórico": (0, 2, 3, 5, 7, 9, 10),
    "frígio": (0, 1, 3, 5, 7, 8, 10),
    "lídio": (0, 2, 4, 6, 7, 9, 11),
    "mixolídio": (0, 2, 4, 5, 7, 9, 10),
    "eólio": (0, 2, 3, 5, 7, 8, 10),
    "lócrio": (0, 1, 3, 5, 6, 8, 10),
}
SCALES = {"maior": MODES["jônio"], "menor natural": MODES["eólio"]}
CHORDS = {
    "maior": ("", (0, 4, 7)), "menor": ("m", (0, 3, 7)),
    "diminuto": ("dim", (0, 3, 6)), "aumentado": ("aug", (0, 4, 8)),
    "dominante com sétima": ("7", (0, 4, 7, 10)),
    "maior com sétima maior": ("maj7", (0, 4, 7, 11)),
    "menor com sétima": ("m7", (0, 3, 7, 10)),
}
CADENCES = {
    "autêntica": "A dominante resolve na tônica. Para ser perfeita, ambas ficam em posição fundamental e a voz superior termina na tônica.",
    "plagal": "A subdominante resolve na tônica no fim da frase.",
    "deceptiva": "A dominante evita a tônica e resolve em outro acorde, frequentemente o do sexto grau.",
    "semicadência": "A frase termina na dominante e cria expectativa de continuação.",
}
DEGREES = ("I", "II", "III", "IV", "V", "VI", "VII")
NAMES = ("Tônica", "Supertônica", "Mediante", "Subdominante", "Dominante", "Superdominante", "Sensível")


def fold(text):
    return normalize("NFD", text.lower().replace("♯", "#").replace("♭", "b")).encode("ascii", "ignore").decode()


def note(text):
    name = fold(text.strip())
    for base in (*SOLFEGE, *LETTERS.lower()):
        if name.startswith(base) and name[len(base):] in ("", "#", "b"):
            return SOLFEGE.get(base, base.upper()) + name[len(base):]
    raise ValueError("Use uma nota de Dó a Si ou C a B, com # ou b se necessário.")


def pitch(name):
    return (NATURAL[LETTERS.index(name[0])] + name.count("#") - name.count("b")) % 12


def spell(root, degree, semitones):
    index = (LETTERS.index(root[0]) + degree) % 7
    delta = (pitch(root) + semitones - NATURAL[index] + 6) % 12 - 6
    return LETTERS[index] + ("#" * delta if delta >= 0 else "b" * -delta)


def scale(root, mode):
    steps = SCALES[mode] if mode in SCALES else MODES[mode]
    return [spell(root, i, step) for i, step in enumerate(steps)]


def pattern(steps):
    return " · ".join("T" if b - a == 2 else "S" for a, b in zip(steps, steps[1:] + (12,)))


def chord(root, quality):
    suffix, steps = CHORDS[quality]
    return root + suffix, [spell(root, i * 2, step) for i, step in enumerate(steps)]


def field(root, mode):
    notes = scale(root, mode)
    degrees = []
    for i, base in enumerate(notes):
        triad = [notes[(i + k) % 7] for k in (0, 2, 4)]
        offsets = tuple((pitch(n) - pitch(base)) % 12 for n in triad)
        suffix = next(symbol for symbol, shape in CHORDS.values() if shape == offsets)
        roman = DEGREES[i].lower() if suffix in ("m", "dim") else DEGREES[i]
        if suffix == "dim":
            roman += "°"
        name = "Subtônica" if i == 6 and mode == "menor natural" else NAMES[i]
        degrees.append(dict(grau=roman, cifra=base + suffix, notas=triad, nome=name))
    return degrees


def interval(first, second):
    """Intervalo simples ascendente, levando em conta a grafia (C–F# ≠ C–Gb)."""
    degree = (LETTERS.index(second[0]) - LETTERS.index(first[0])) % 7
    distance = (pitch(second) - pitch(first)) % 12
    if degree == 6 and distance == 0:
        distance = 12
    delta = distance - NATURAL[degree]
    if degree == 0 and distance == 0:
        return "Uníssono", 0
    if degree in (0, 3, 4):
        qualities = {-1: "diminuta", 0: "justa", 1: "aumentada"}
    else:
        qualities = {-2: "diminuta", -1: "menor", 0: "maior", 1: "aumentada"}
    if delta not in qualities:
        raise ValueError("Tente um intervalo simples com menos alterações.")
    return f"{degree + 1}ª {qualities[delta]}", distance
