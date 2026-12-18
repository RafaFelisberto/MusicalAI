"""Análise exploratória de trechos curtos em PCM, sem persistir o envio."""
import math
import wave
from typing import Dict, List, Tuple

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks, resample_poly

RATE = 22050
HOP = 512
MAX_SECONDS = 60


def read_pcm(stream):
    try:
        with wave.open(stream, "rb") as wav:
            sr, frames = wav.getframerate(), wav.getnframes()
            channels, width = wav.getnchannels(), wav.getsampwidth()
            if width != 2 or channels not in (1, 2) or not 8000 <= sr <= 96000:
                raise ValueError("Envie WAV PCM de 16 bits, mono ou estéreo, entre 8 e 96 kHz.")
            if not sr <= frames <= sr * MAX_SECONDS:
                raise ValueError("Escolha um trecho de 1 a 60 segundos.")
            raw = wav.readframes(frames)
    except (wave.Error, EOFError, OSError) as exc:
        raise ValueError("Arquivo WAV inválido.") from exc
    if len(raw) != frames * channels * width:
        raise ValueError("O arquivo está incompleto.")
    data = np.frombuffer(raw, dtype="<i2").reshape(-1, channels).mean(axis=1) / 32768
    data -= data.mean()
    if np.max(np.abs(data)) < 0.001:
        raise ValueError("O trecho está em silêncio ou com volume muito baixo.")
    factor = math.gcd(sr, RATE)
    return resample_poly(data, RATE // factor, sr // factor)


def estimate_tempo(samples):
    # Picos de energia com intervalos regulares. Abstém-se em sons sustentados.
    block = RATE // 100
    energy = np.sqrt(np.mean(samples[:len(samples)//block*block].reshape(-1, block)**2, axis=1))
    onset = np.maximum(np.diff(energy), 0)
    peaks, _ = find_peaks(onset, height=energy.max() * .15, distance=24)
    if len(peaks) < 4:
        return None
    gaps = np.diff(peaks)
    period = np.median(gaps)
    if period > 150 or np.mean(abs(gaps - period) <= .12 * period) < .7:
        return None
    return round(float(60 * RATE / (block * period)), 1)


def chromagram(samples):
    size = 4096
    windows = np.lib.stride_tricks.sliding_window_view(samples, size)[::HOP]
    freq = np.fft.rfftfreq(size, 1 / RATE)
    band = (freq >= 65) & (freq <= 2000)
    midi = np.rint(69 + 12 * np.log2(freq[band] / 440)).astype(int)
    hann = np.hanning(size)
    columns = []
    for window in windows:
        power = np.abs(np.fft.rfft(window * hann)[band]) ** 2
        columns.append(np.bincount(midi % 12, weights=power, minlength=12))
    return uniform_filter1d(np.sqrt(np.array(columns).T), size=5, axis=1)


class AudioAnalyzer:
    """Classe para análise avançada de áudio musical."""

    def __init__(self):
        self.note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

        # Perfis de tonalidade Krumhansl-Schmuckler otimizados
        self.major_profile = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
        self.minor_profile = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

        # Templates de acordes expandidos com pesos otimizados
        self.chord_templates = {
            'major': [1.0, 0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0],
            'minor': [1.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0],
            'dim': [1.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.7, 0.0, 0.0, 0.0, 0.0, 0.0],
            'aug': [1.0, 0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0, 0.7, 0.0, 0.0, 0.0],
            'sus2': [1.0, 0.0, 0.7, 0.0, 0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0],
            'sus4': [1.0, 0.0, 0.0, 0.0, 0.0, 0.7, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0],
            'maj7': [1.0, 0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.7],
            'min7': [1.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.6, 0.0],
            'dom7': [1.0, 0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.9, 0.0, 0.0, 0.7, 0.0],
            'dim7': [1.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.7, 0.0, 0.0, 0.6, 0.0, 0.0],
            'maj9': [1.0, 0.0, 0.6, 0.0, 0.8, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.7],
            'min9': [1.0, 0.0, 0.6, 0.8, 0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.6, 0.0],
            'add9': [1.0, 0.0, 0.5, 0.0, 0.8, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0],
            'min6': [1.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0, 0.9, 0.0, 0.6, 0.0, 0.0],
            'maj6': [1.0, 0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.9, 0.0, 0.6, 0.0, 0.0]
        }

        # Configurações de análise otimizadas
        self.segment_length = 3.0  # segundos por segmento
        self.overlap_ratio = 0.5   # 50% de sobreposição entre segmentos
        self.min_chord_confidence = 0.65  # Confiança mínima para detecção de acordes
        self.key_change_threshold = 0.15   # Limiar para detectar mudanças de tonalidade

        # Centralize uma única vez para comparar todas as tríades e extensões.
        suffix = {"major": "", "minor": "m", "dom7": "7", "min7": "m7", "min9": "m9",
                  "maj6": "6", "min6": "m6"}
        self.labels = []
        templates = []
        for i, root in enumerate(self.note_names):
            for quality, template in self.chord_templates.items():
                self.labels.append(root + suffix.get(quality, quality))
                templates.append(np.roll(template, i))
        centered = templates - np.mean(templates, axis=1, keepdims=True)
        self.templates = centered / np.linalg.norm(centered, axis=1, keepdims=True)

    def analyze_audio_file(self, file_path):
        y = read_pcm(file_path)
        chroma = chromagram(y)
        duration = len(y) / RATE
        key, confidence = self.detect_key_krumhansl_schmuckler_enhanced(chroma)
        segments, changes = self.analyze_segments_optimized(chroma, RATE, HOP, duration)
        envelope = [float(np.max(np.abs(chunk))) for chunk in np.array_split(y, 160)]
        return {
            "tonalidade_global": key, "confianca_tonalidade": confidence,
            "tempo": estimate_tempo(y), "duracao": duration,
            "acordes_globais_detectados": self._rank_chords(chroma, 43, 8),
            "analise_segmentada": segments, "mudancas_tonalidade": changes,
            "forma_onda": envelope,
            "croma": dict(zip(self.note_names, (chroma.mean(axis=1) / chroma.max()).tolist())),
        }

    def detect_key_krumhansl_schmuckler_enhanced(self, chroma: np.ndarray) -> Tuple[str, float]:
        """Detecta tonalidade com algoritmo Krumhansl-Schmuckler melhorado."""
        # Calcula o perfil de croma médio com pesos temporais
        weights = np.linspace(0.8, 1.2, chroma.shape[1])  # Dá mais peso ao final
        chroma_weighted = chroma * weights
        chroma_mean = np.mean(chroma_weighted, axis=1)

        # Normaliza o perfil
        if np.sum(chroma_mean) > 0:
            chroma_mean = chroma_mean / np.sum(chroma_mean)

        if np.ptp(chroma_mean) < 1e-8 or np.sum(chroma_mean > chroma_mean.max() * .15) < 4:
            return None, 0.0
        correlations = []

        # Testa todas as 24 tonalidades
        for i in range(12):
            # Tonalidade maior
            major_template = np.roll(self.major_profile, i)
            major_template = major_template / np.sum(major_template)
            major_corr = np.corrcoef(chroma_mean, major_template)[0, 1]
            if not np.isnan(major_corr):
                correlations.append((major_corr, f"{self.note_names[i]} maior"))

            # Tonalidade menor
            minor_template = np.roll(self.minor_profile, i)
            minor_template = minor_template / np.sum(minor_template)
            minor_corr = np.corrcoef(chroma_mean, minor_template)[0, 1]
            if not np.isnan(minor_corr):
                correlations.append((minor_corr, f"{self.note_names[i]} menor"))

        # Retorna a tonalidade com maior correlação
        correlations.sort(reverse=True)
        best_correlation, best_key = correlations[0]

        return (best_key if best_correlation >= .55 else None), float(best_correlation)

    def analyze_segments_optimized(self, chroma: np.ndarray, sr: int, hop_length: int, duration: float) -> Tuple[List[Dict], List[Dict]]:
        """Análise segmentada otimizada com sobreposição."""
        frames_per_segment = int(self.segment_length * sr / hop_length)
        hop_frames = int(frames_per_segment * (1 - self.overlap_ratio))

        segmented_analysis = []
        key_changes = []
        previous_key = None
        previous_confidence = 0

        for i in range(0, chroma.shape[1] - frames_per_segment + 1, hop_frames):
            start_time = i * hop_length / sr
            end_time = min((i + frames_per_segment) * hop_length / sr, duration)

            # Extrai segmento de croma
            segment_chroma = chroma[:, i:i+frames_per_segment]

            if segment_chroma.shape[1] > 0:
                # Detecção de tonalidade do segmento
                segment_key, key_confidence = self.detect_key_krumhansl_schmuckler_enhanced(segment_chroma)

                # Detecção de acordes do segmento
                segment_chords = self._rank_chords(segment_chroma, 22, 4)

                # Análise de estabilidade harmônica
                harmonic_stability = self.calculate_harmonic_stability(segment_chroma)

                segmented_analysis.append({
                    'start_time': start_time,
                    'end_time': end_time,
                    'tonalidade_segmento': segment_key,
                    'confianca_tonalidade': key_confidence,
                    'acordes_segmento': segment_chords,
                    'estabilidade_harmonica': harmonic_stability
                })

                # Detecta mudanças de tonalidade significativas
                if (previous_key and segment_key and previous_key != segment_key and
                    abs(key_confidence - previous_confidence) > self.key_change_threshold):
                    key_changes.append({
                        'time': start_time,
                        'from_key': previous_key,
                        'to_key': segment_key,
                        'confidence_change': abs(key_confidence - previous_confidence)
                    })

                previous_key = segment_key
                previous_confidence = key_confidence

        return segmented_analysis, key_changes

    def _rank_chords(self, chroma, window_size, limit):
        totals = {}
        for i in range(0, chroma.shape[1], window_size // 2):
            vector = chroma[:, i:i+window_size].mean(axis=1)
            chord, score = self.detect_chord_in_window_enhanced(vector)
            if chord and score > self.min_chord_confidence:
                totals[chord] = totals.get(chord, 0) + score
        return sorted(totals, key=totals.get, reverse=True)[:limit]

    def detect_chord_in_window_enhanced(self, chroma_vector):
        if np.count_nonzero(chroma_vector > .15 * chroma_vector.max()) < 3:
            return None, 0.0
        centered = chroma_vector - chroma_vector.mean()
        norm = np.linalg.norm(centered)
        if norm < 1e-8:
            return None, 0.0
        scores = self.templates @ (centered / norm)
        best = int(np.argmax(scores))
        return self.labels[best], float(scores[best])

    def calculate_harmonic_stability(self, chroma: np.ndarray) -> float:
        """Calcula a estabilidade harmônica de um segmento."""
        # Calcula a variância temporal do croma
        chroma_var = np.var(chroma / max(1e-8, chroma.max()), axis=1)
        stability = 1.0 - np.mean(chroma_var)
        return float(np.clip(stability, 0, 1))
