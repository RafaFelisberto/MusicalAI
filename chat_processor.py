"""Consultas locais com gramática limitada e exemplos em português."""
import re

from music_theory import (
    CADENCES, CHORDS, DEGREES, MODES, SCALES, chord, field, fold, interval, note, pattern, scale,
)
from practice import TOPICS

NOTE = r"(?:sol|do|re|mi|fa|la|si|[a-g])[#b]?"
HELP = ("Posso consultar notas, intervalos, escalas, acordes, modos e funções. "
        "Tente “intervalo entre Dó e Mi”, “acorde de Bb”, “modo D dórico” ou “campo harmônico de Sol maior”.")


def answer(text):
    query = re.sub(r"\s+", " ", fold(text).strip(" .!?\n\t"))
    query = query.replace(" sustenido", "#").replace(" bemol", "b")
    if "intervalo" in query:
        match = re.search(rf"intervalo (?:entre |de )?({NOTE}) (?:e|a|ate|para) ({NOTE})$", query)
        if match:
            a, b = map(note, match.groups())
            label, steps = interval(a, b)
            return f"{a} até {b} em sentido ascendente — {label} ({'1 semitom' if steps == 1 else f'{steps} semitons'})."
    if "cadencia" in query:
        for name, explanation in CADENCES.items():
            if fold(name) in query:
                return f"{name.capitalize()} — {explanation}"
        return TOPICS["cadencias"][1]
    function = re.search(r"funcao harmonica (?:do grau )?([iv]+) na tonalidade (maior|menor)$", query)
    if function and function[1].upper() in DEGREES:
        mode, root = ("maior", "C") if function[2] == "maior" else ("menor natural", "A")
        d = field(root, mode)[DEGREES.index(function[1].upper())]
        return f"{d['grau']} — {d['nome']}. Em {root} {mode}, o acorde é {d['cifra']}."
    short = re.fullmatch(rf"(campo harmonico|escala) (?:de |em )?({NOTE})m", query)
    if short:
        query = f"{short[1]} de {short[2]} menor"
    match = re.search(rf"(campo harmonico|escala) (?:de |em )?({NOTE})(?: (maior|menor|menor natural))?$", query)
    if match:
        kind, root, quality = match.groups()
        root = note(root)
        mode = "maior" if quality in ("maior", None) else "menor natural"
        if kind == "escala":
            return (f"{root} {mode} — {' · '.join(scale(root, mode))} · {root}\n"
                    f"{pattern(SCALES[mode])} (T = tom, S = semitom).")
        return f"Campo harmônico de {root} {mode}\n" + "\n".join(
            f"{d['grau']} · {d['cifra']} ({' '.join(d['notas'])}) — {d['nome']}" for d in field(root, mode))
    for mode, steps in MODES.items():
        name = fold(mode)
        match = re.search(rf"\b({NOTE}) {name}$", query) or re.search(rf"{name} (?:de |em )?({NOTE})$", query)
        if match:
            root = note(match[1])
            return f"{root} {mode} — {' · '.join(scale(root, mode))}\n{pattern(steps)} (T = tom, S = semitom)."
    match = re.search(rf"(?:^|\bacorde (?:de )?)({NOTE})\s*(maior|menor|m|dim|aug|maj7|m7|7|diminuto|aumentado)?$", query)
    if match:
        root, suffix = match.groups()
        quality = next((k for k, (s, _) in CHORDS.items() if s == (suffix or "")), suffix)
        symbol, notes = chord(note(root), quality)
        return f"{symbol} ({quality}) — {' · '.join(notes)}. Semitons desde a fundamental — {', '.join(map(str, CHORDS[quality][1]))}."
    for title, description in TOPICS.values():
        if fold(title).rstrip("s") in query:
            return description + "\n" + HELP
    return HELP
