"""Banco de questões reproduzível. O cliente recebe o gabarito só na correção."""
from dataclasses import dataclass
from random import Random, SystemRandom

from music_theory import (
    CADENCES, CHORDS, LETTERS, MODES, SCALES, chord, field, interval, pattern, pitch, scale, spell,
)

TOPICS = {
    "notas": ("Notas e cifras", "Dó, Ré, Mi, Fá, Sol, Lá e Si correspondem a C, D, E, F, G, A e B. Um sustenido (#) sobe um semitom. Um bemol (b) desce um."),
    "intervalos": ("Intervalos", "Conte as letras incluindo as duas pontas para descobrir o número. Depois conte os semitons para definir a qualidade. De C até E são três letras e quatro semitons."),
    "acordes": ("Acordes", "Empilhe duas terças. Na tríade maior, a terça fica 4 semitons acima da fundamental. Na menor, fica 3. A quinta justa fica a 7 semitons nas duas."),
    "escalas": ("Escalas", "T é um tom (2 semitons) e S é um semitom. Na escala maior, os semitons ficam entre os graus 3 e 4 e entre 7 e 8. Na menor natural, ficam entre 2 e 3 e entre 5 e 6."),
    "campo": ("Campo harmônico", "Monte uma tríade sobre cada grau da escala pulando uma nota por vez. Maiúsculas indicam acordes maiores, minúsculas indicam menores e ° indica diminutos."),
    "ouvido": ("Treino de ouvido", "Ouça um acorde isolado. Compare a distância da nota mais grave até a terça. Uma terça menor fica um semitom abaixo da terça maior. Após responder, compare as duas sonoridades com o mesmo baixo."),
    "modos": ("Modos gregos", "Cada modo muda o ponto de partida da escala maior. Com a mesma tônica, compare o dórico ao menor natural. O sexto grau do dórico é um semitom mais alto."),
    "cadencias": ("Cadências", "Uma cadência marca o fim de uma frase. Observe onde ela termina e qual função vem antes. " + " ".join(f"{k.capitalize()} — {v}" for k, v in CADENCES.items())),
}
BASIC = ("C", "G", "F", "D", "A", "E", "Bb")
EXTRA = ("Eb", "Ab", "Db", "B", "F#")
INTERVALS = ((1, 1), (1, 2), (2, 3), (2, 4), (3, 5), (4, 7),
             (3, 6), (4, 6), (5, 8), (5, 9), (6, 10), (6, 11))
SOL = ("Dó", "Ré", "Mi", "Fá", "Sol", "Lá", "Si")


@dataclass(frozen=True)
class Question:
    topic: str
    prompt: str
    answer: str
    choices: tuple
    explanation: str
    sound: tuple = ()


def bank(advanced):
    roots = BASIC + EXTRA if advanced else BASIC
    for letter, name in zip(LETTERS, SOL):
        reason = f"{letter} é a cifra de {name}. A ordem a partir de Dó é C, D, E, F, G, A, B."
        yield Question("notas", f"Qual letra representa {name}?", letter, tuple(LETTERS), reason)
        yield Question("notas", f"Qual é o nome da nota {letter}?", name, SOL, reason)

    shapes = INTERVALS if advanced else INTERVALS[:6]
    labels = tuple(interval("C", spell("C", i, s))[0] for i, s in shapes)
    qualities = tuple(CHORDS)[:7 if advanced else 2]
    for root in roots:
        for i, s in shapes:
            end = spell(root, i, s)
            label, _ = interval(root, end)
            unit = "1 semitom" if s == 1 else f"{s} semitons"
            yield Question("intervalos", f"Qual é o intervalo ascendente de {root} até {end}?",
                           label, labels, f"Contando de {root} até {end}, há {i+1} letras e {unit}. Isso forma uma {label}.")

        symbols = tuple(chord(root, quality)[0] for quality in qualities)
        for quality in qualities:
            symbol, notes = chord(root, quality)
            steps = CHORDS[quality][1]
            reason = (f"{symbol} ({quality}) reúne {' · '.join(notes)}. "
                      f"Distâncias em semitons a partir de {root} — {', '.join(map(str, steps))}.")
            yield Question("acordes", f"Qual cifra representa {' · '.join(notes)}?",
                           symbol, symbols, reason)
            if quality in ("maior", "menor", "aumentado", "diminuto"):
                options = ("maior", "menor", "aumentado", "diminuto")[:4 if advanced else 2]
                yield Question("ouvido", f"Qual é a qualidade da tríade com baixo em {root}?",
                               quality, options, reason, tuple(60 + pitch(root) + n for n in steps))

        for mode, steps in SCALES.items():
            notes = scale(root, mode)
            degrees = field(root, mode)
            for i in range(1, 7):
                yield Question("escalas", f"Qual é o {i+1}º grau de {root} {mode}?",
                               notes[i], tuple(notes[1:]),
                               f"{' · '.join(notes)}. Conte {root} como grau 1. O padrão até a oitava é {pattern(steps)}.")
                d = degrees[i]
                yield Question("campo", f"Qual é a tríade do {i+1}º grau de {root} {mode}?",
                               d["cifra"], tuple(item["cifra"] for item in degrees),
                               f"{d['grau']} · {d['nome']}. Partindo de {notes[i]} e alternando graus, obtemos {' · '.join(d['notas'])}.")
        for mode, steps in MODES.items():
            notes = scale(root, mode)
            yield Question("modos", f"Qual modo começa em {root} e usa {' · '.join(notes)}?",
                           mode, tuple(MODES), f"No modo {mode}, a sequência de tons e semitons até a oitava é {pattern(steps)}.")

    for label, definition in CADENCES.items():
        yield Question("cadencias", f"Que cadência é esta? {definition}", label, tuple(CADENCES),
                       f"Cadência {label}. {definition}" if label != "semicadência" else f"Semicadência. {definition}")
        yield Question("cadencias", f"Qual descrição corresponde a “{label}”?", definition,
                       tuple(CADENCES.values()), definition)


BANKS = {level: tuple(bank(level == "intermediario")) for level in ("basico", "intermediario")}


def select_questions(topic, level, count, seed=None):
    rng = Random(seed) if seed is not None else SystemRandom()
    pool = BANKS[level]
    topics = list(TOPICS) if topic == "misto" else [topic]
    groups = {t: [i for i, q in enumerate(pool) if q.topic == t] for t in topics}
    for group in groups.values():
        rng.shuffle(group)
    selected = []
    while len(selected) < count and any(groups.values()):
        rng.shuffle(topics)
        for t in topics:
            if groups[t]:
                selected.append(groups[t].pop())
            if len(selected) == count:
                break
    return [public_question(level, index) for index in selected]


def public_question(level, index):
    q = BANKS[level][index]
    key = f"{level}-{index}"
    rng = Random(key)
    others = [c for c in q.choices if c != q.answer]
    options = [q.answer, *rng.sample(others, min(len(others), 3))]
    rng.shuffle(options)
    return dict(id=key, tipo=q.topic, pergunta=q.prompt, opcoes=options, som=q.sound)


def check(key, answer):
    level, _, index = key.partition("-")
    if level not in BANKS or not index.isdecimal() or int(index) >= len(BANKS[level]):
        raise ValueError("Questão inválida.")
    q = BANKS[level][int(index)]
    if answer not in public_question(level, int(index))["opcoes"]:
        raise ValueError("Escolha uma das alternativas.")
    result = dict(acertou=answer == q.answer, resposta=q.answer, explicacao=q.explanation)
    if q.sound:
        result["comparar"] = {
            label: [q.sound[0] + step for step in CHORDS[label][1]]
            for label in q.choices
        }
    return result
