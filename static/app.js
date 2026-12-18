"use strict";
const $ = id => document.getElementById(id);
const storageKey = "musicalai.stats.v1";
let lessons, queue, attempts, selected, pending = false;
let audio, enabled = true, activeSound, persistent = true;
let historyData = {};

function element(tag, text, css) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (css) node.className = css;
  return node;
}

function message(text = "") {
  $("message").hidden = !text;
  $("message").textContent = text;
}

async function api(path, body) {
  const request = body === undefined ? {} : {method: "POST", body};
  if (body && !(body instanceof FormData)) {
    request.headers = {"Content-Type": "application/json"};
    request.body = JSON.stringify(body);
  }
  const response = await fetch(path, request);
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "Revise os dados informados.");
  return data;
}

function page(id) {
  message();
  document.querySelectorAll("main > section").forEach(section => section.hidden = section.id !== id);
  document.querySelectorAll("nav button").forEach(button => {
    if (button.dataset.page === id) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  if (id === "stats") renderStats();
  window.scrollTo(0, 0);
}
document.querySelectorAll("nav button").forEach(b => b.onclick = () => page(b.dataset.page));

// Um único evento sonoro por gesto. O acorde soa simultaneamente.
async function play(notes) {
  if (!enabled) return message("Ative o som no topo da página para ouvir.");
  try {
    message();
    audio ??= new AudioContext();
    await audio.resume();
    activeSound?.disconnect();
    const gain = audio.createGain();
    activeSound = gain;
    gain.connect(audio.destination);
    const now = audio.currentTime;
    gain.gain.setValueAtTime(0, now);
    gain.gain.linearRampToValueAtTime(.21 / notes.length, now + .025);
    gain.gain.exponentialRampToValueAtTime(.0001, now + 1.7);
    for (const midi of notes) {
      const osc = audio.createOscillator();
      osc.frequency.value = 440 * 2 ** ((midi - 69) / 12);
      osc.connect(gain);
      osc.start(now);
      osc.stop(now + 1.75);
    }
  } catch {
    message("O navegador não conseguiu iniciar o áudio. Tente outro navegador ou tema.");
  }
}

$("sound").onclick = () => {
  enabled = !enabled;
  if (!enabled) activeSound?.disconnect();
  $("sound").setAttribute("aria-pressed", enabled);
  message();
};
let white = 0;
"C C# D D# E F F# G G# A A# B C".split(" ").forEach((note, i) => {
  const black = note.includes("#");
  const name = note + (i === 12 ? 5 : 4);
  const key = element("button", black ? "" : note, black ? "black" : "");
  if (black) key.style.left = white * 12.5 + "%";
  else white++;
  key.title = name;
  key.setAttribute("aria-label", name);
  key.onclick = () => {
    $("played").textContent = name;
    play([60 + i]);
  };
  $("keys").append(key);
});

function lock(value) {
  pending = value;
  for (const id of ["start", "again", "review", "practice", "weak", "topic", "level"]) {
    $(id).disabled = value;
  }
}

async function begin(topic = $("topic").value) {
  if (pending) return;
  lock(true);
  message();
  try {
    const data = await api("/treino", {tipo: topic, nivel: $("level").value, quantidade: 5});
    $("topic").value = topic;
    run(data.questoes);
    page("train");
  } catch (e) {
    message("Não foi possível iniciar o treino. " + e.message);
  } finally {
    lock(false);
  }
}

function run(questions) {
  queue = questions;
  attempts = [];
  $("result").hidden = true;
  $("question").hidden = false;
  renderQuestion();
}

function progress() {
  $("score").textContent = "Acertos · " + attempts.filter(a => a.acertou).length;
  $("steps").replaceChildren(...queue.map((_, i) => {
    const state = attempts[i] ? (attempts[i].acertou ? "right" : "wrong") : i === attempts.length && $("feedback").hidden ? "current" : "";
    return element("span", "", state);
  }));
}

function renderQuestion() {
  const q = queue[attempts.length];
  const lesson = lessons[q.tipo];
  selected = undefined;
  $("position").textContent = "Questão " + (attempts.length + 1) + " de " + queue.length;
  $("category").textContent = $("guideTitle").textContent = lesson.titulo;
  const hints = {
    notas: "As cifras seguem a ordem do alfabeto a partir de Lá. Depois da sétima letra, volte ao início.",
    cadencias: "Identifique a função em que a frase termina. Se houver repouso na tônica, procure qual função veio imediatamente antes.",
  };
  $("guideText").textContent = hints[q.tipo] || lesson.resumo;
  $("more").onclick = () => {
    $("lesson").value = q.tipo;
    showLesson();
    page("study");
  };
  $("prompt").textContent = q.pergunta;
  $("hear").hidden = !q.som.length;
  $("hear").onclick = () => play(q.som);
  $("feedback").hidden = true;
  progress();
  $("tip").textContent = "Escolha uma alternativa.";
  $("next").disabled = true;
  $("next").textContent = "Confirmar";
  $("options").className = q.opcoes.some(x => x.length > 16) ? "long" : "";
  $("options").replaceChildren(...q.opcoes.map((option, i) => {
    const button = element("button");
    button.append(element("span", "ABCD"[i]), option);
    button.setAttribute("aria-pressed", false);
    button.onclick = () => {
      if (pending) return;
      selected = option;
      for (const b of $("options").children) b.setAttribute("aria-pressed", b === button);
      $("next").disabled = false;
      $("tip").textContent = "Você pode mudar sua escolha.";
    };
    return button;
  }));
  $("next").onclick = () => submit(q);
  if (attempts.length) $("prompt").focus();
}

async function submit(q) {
  if (pending || selected === undefined) return;
  lock(true);
  $("next").disabled = true;
  message();
  try {
    const result = await api("/corrigir", {id: q.id, resposta: selected});
    attempts.push({...result, q, selected});
    record(q.tipo, result.acertou);
    [...$("options").children].forEach((b, i) => {
      b.disabled = true;
      if (q.opcoes[i] === result.resposta) b.className = "right";
      else if (q.opcoes[i] === selected) b.className = "wrong";
    });
    const feedback = $("feedback");
    feedback.className = result.acertou ? "right" : "wrong";
    const label = result.acertou ? "Acertou!" : "Resposta correta — " + result.resposta;
    feedback.replaceChildren(element("strong", label), element("div", result.explicacao));
    if (result.comparar) {
      const buttons = element("div", undefined, "buttons");
      for (const [name, notes] of Object.entries(result.comparar)) {
        const button = element("button", "▶ " + name);
        button.onclick = () => play(notes);
        buttons.append(button);
      }
      feedback.append(buttons);
    }
    feedback.hidden = false;
    progress();
    const done = attempts.length === queue.length;
    $("tip").textContent = done ? "Treino concluído." : "Resposta registrada.";
    $("next").textContent = done ? "Ver resultado" : "Próxima →";
    $("next").onclick = done ? finish : renderQuestion;
    $("next").disabled = false;
    $("next").focus({preventScroll: true});
  } catch (e) {
    message("Falha ao corrigir. " + e.message);
  } finally {
    lock(false);
    $("next").disabled = false;
  }
}

function finish() {
  const missed = attempts.filter(a => !a.acertou);
  $("question").hidden = true;
  $("result").hidden = false;
  $("total").textContent = (queue.length - missed.length) + " de " + queue.length + " respostas corretas";
  $("recap").replaceChildren(...attempts.map(a => {
    const detail = element("details");
    detail.open = !a.acertou;
    detail.append(element("summary", (a.acertou ? "✓ " : "✗ ") + a.q.pergunta),
      element("p", "Você escolheu " + a.selected + ". Resposta correta — " + a.resposta + "."),
      element("p", a.explicacao));
    return detail;
  }));
  $("review").hidden = !missed.length;
  $("review").onclick = () => run(missed.map(a => a.q));
  $("total").focus();
}
$("settings").onsubmit = e => { e.preventDefault(); begin(); };
$("again").onclick = () => begin();

function showLesson() {
  $("summary").textContent = lessons[$("lesson").value].resumo;
}
$("lesson").onchange = showLesson;
$("practice").onclick = () => begin($("lesson").value);
$("ask").onsubmit = async e => {
  e.preventDefault();
  const button = $("ask").querySelector("button");
  button.disabled = true;
  message();
  try {
    $("answer").textContent = (await api("/perguntar", {texto: $("query").value})).resposta;
  } catch (e) { message(e.message); }
  finally { button.disabled = false; }
};
for (const example of ["Escala de Fá maior", "Campo harmônico de Lá menor", "Intervalo entre C e Eb", "Acorde de G7", "Modo D dórico"]) {
  const b = element("button", example, "soft");
  b.onclick = () => {
    $("query").value = example;
    $("ask").requestSubmit();
  };
  $("examples").append(b);
}

function save() {
  try { localStorage.setItem(storageKey, JSON.stringify(historyData)); }
  catch { persistent = false; }
}

function record(topic, correct) {
  const item = historyData[topic] ??= {hits: 0, count: 0};
  item.count++;
  if (correct) item.hits++;
  save();
}

function metric(label, value, max, text) {
  const line = element("div", undefined, "metric");
  const bar = element("progress");
  bar.max = max;
  bar.value = value;
  bar.setAttribute("aria-label", label);
  line.append(label, bar, element("span", text));
  return line;
}

function renderStats() {
  const rows = Object.entries(historyData).sort(([, a], [, b]) => a.hits/a.count - b.hits/b.count);
  const hits = rows.reduce((n, [, item]) => n + item.hits, 0);
  const count = rows.reduce((n, [, item]) => n + item.count, 0);
  $("performance").textContent = count ? hits + " acertos em " + count + " tentativas · " + Math.round(100*hits/count) + "%" : "Seu primeiro treino começa aqui.";
  $("historyNote").textContent = "Cada resposta confirmada conta, inclusive nas revisões. " +
    (persistent ? "Histórico salvo só neste navegador." : "Armazenamento indisponível. Histórico temporário.");
  $("breakdown").replaceChildren(...rows.map(([k, item]) =>
    metric(lessons[k].titulo, item.hits, item.count, item.hits + " / " + item.count)));
  $("clear").hidden = !count;
  $("weak").textContent = count ? "Praticar " + lessons[rows[0][0]].titulo.toLowerCase() : "Começar treino";
  $("weak").onclick = () => begin(count ? rows[0][0] : "notas");
}
$("clear").onclick = () => {
  if (confirm("Apagar todas as estatísticas deste navegador?")) {
    historyData = {};
    save();
    renderStats();
  }
};

async function init() {
  lock(true);
  try {
    lessons = await api("/licoes");
    for (const [key, lesson] of Object.entries(lessons)) {
      $("topic").add(new Option(lesson.titulo, key));
      $("lesson").add(new Option(lesson.titulo, key));
    }
    $("topic").add(new Option("Treino misto", "misto"));
    $("topic").value = "intervalos";
    showLesson();
    try {
      const stored = JSON.parse(localStorage.getItem(storageKey) || "{}");
      for (const key of Object.keys(lessons)) {
        const row = stored?.[key];
        if (row && Number.isSafeInteger(row.count) && row.count > 0 &&
            Number.isSafeInteger(row.hits) && row.hits >= 0 && row.hits <= row.count) historyData[key] = row;
      }
    } catch { persistent = false; }
    lock(false);
    await begin();
  } catch {
    message("Não foi possível carregar as lições. Atualize a página para tentar novamente.");
  }
}

// Decodificação local para aceitar os formatos do navegador com uma única API PCM.
async function pcmFile(file) {
  if (!file || file.size > 12 * 1024 ** 2) throw Error("Selecione um áudio de até 12 MB.");
  const rate = 22050;
  const context = new OfflineAudioContext(1, 1, rate);
  const decoded = await context.decodeAudioData(await file.arrayBuffer());
  if (decoded.duration < 1 || decoded.duration > 60) throw Error("Escolha um trecho de 1 a 60 segundos.");
  const mono = new Float32Array(decoded.length);
  for (let c = 0; c < decoded.numberOfChannels; c++) {
    const channel = decoded.getChannelData(c);
    for (let i = 0; i < mono.length; i++) mono[i] += channel[i] / decoded.numberOfChannels;
  }
  const data = new DataView(new ArrayBuffer(44 + mono.length * 2));
  function ascii(offset, text) {
    for (let i = 0; i < text.length; i++) data.setUint8(offset + i, text.charCodeAt(i));
  }
  ascii(0, "RIFF");
  data.setUint32(4, data.byteLength - 8, true);
  ascii(8, "WAVEfmt ");
  data.setUint32(16, 16, true);
  data.setUint16(20, 1, true);
  data.setUint16(22, 1, true);
  data.setUint32(24, rate, true);
  data.setUint32(28, rate * 2, true);
  data.setUint16(32, 2, true);
  data.setUint16(34, 16, true);
  ascii(36, "data");
  data.setUint32(40, mono.length * 2, true);
  mono.forEach((v, i) => data.setInt16(44 + 2*i, Math.max(-1, Math.min(1, v)) * 32767, true));
  return new Blob([data], {type: "audio/wav"});
}

function showAnalysis(a) {
  const canvas = element("canvas");
  canvas.width = a.forma_onda.length * 5;
  canvas.height = 120;
  canvas.setAttribute("aria-label", "Picos de amplitude ao longo do trecho");
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#6442d6";
  const peak = Math.max(...a.forma_onda);
  a.forma_onda.forEach((value, i) => {
    const h = Math.max(1, value / peak * 116);
    ctx.fillRect(i*5, 60 - h/2, 3, h);
  });
  const tones = Object.entries(a.croma).sort((a, b) => b[1] - a[1]);
  $("analysis").replaceChildren(element("h3", "Trecho de " + a.duracao.toFixed(1) + " s"), canvas,
    element("p", "Tonalidade estimada — " + (a.tonalidade_global || "inconclusiva")),
    element("p", "Andamento — " + (a.tempo ? a.tempo + " BPM" : "inconclusivo")),
    element("p", "Possíveis acordes — " + (a.acordes_globais_detectados.join(", ") || "inconclusivo")),
    element("h3", "Notas com mais energia"),
    ...tones.slice(0, 5).map(([n, v]) => metric(n, v, tones[0][1], Math.round(100*v/tones[0][1]) + "%")));
}
$("upload").onsubmit = async e => {
  e.preventDefault();
  const button = $("upload").querySelector("button");
  button.disabled = true;
  message();
  $("analysis").textContent = "Analisando…";
  try {
    const form = new FormData();
    form.append("file", await pcmFile($("file").files[0]), "trecho.wav");
    showAnalysis((await api("/analisar_audio", form)).analise);
  } catch (e) {
    $("analysis").textContent = e.name === "EncodingError" ? "Não foi possível ler o áudio. Tente um WAV válido." : e.message;
  } finally { button.disabled = false; }
};
init();
