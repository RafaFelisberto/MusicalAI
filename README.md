# MusicalAI

Estúdio local para aprender teoria musical, comparar acordes isolados e testar hipóteses sobre uma gravação. O tutor em português usa regras e cálculos determinísticos. Funciona sem chave de API e sem serviços de IA externos.

## Rodar no Windows

Use Python 3.12. No PowerShell, na pasta do projeto, execute

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe main.py
```

No Linux ou macOS, use `python3 -m venv .venv` e substitua o executável das duas últimas linhas por `.venv/bin/python`. Para usar sem os testes, basta instalar `requirements.txt`.

Abra [o estúdio](http://127.0.0.1:8000) pelo servidor. A [documentação interativa](http://127.0.0.1:8000/docs) permite testar a API. Abrir o HTML diretamente deixa a interface sem acesso ao servidor.

## Um primeiro roteiro de estudo

1. Em **Teoria**, consulte “Escala de Fá maior”. Identifique a nota que leva bemol e conte os semitons entre graus vizinhos.
2. Em **Treinar**, escolha **Notas e cifras**, depois **Intervalos**. Responda cinco questões por tema. Use o teclado para conferir a distância entre duas notas. As teclas pretas também são clicáveis.
3. Em **Acordes**, tente reconhecer a terça. Em **Treino de ouvido**, ouça o acorde antes de responder. Após confirmar, compare as alternativas com o mesmo baixo. No nível intermediário também aparecem tríades aumentadas e diminutas.
4. Explore **Escalas**, **Campo harmônico**, **Modos gregos** e **Cadências**. Para uma sessão variada escolha **Treino misto**. Aplique o tema e o nível escolhidos com **Novo treino**.
5. Selecione **Ver resultado** e **Revisar erros**. **Progresso** indica o tema com a menor proporção de acertos. Cada resposta confirmada entra na contagem, inclusive na revisão. Só os totais por tema ficam no armazenamento local do navegador. Recarregar inicia outra sessão.

O nível intermediário amplia o conjunto de tônicas, intervalos e acordes. Os exercícios de notas e cadências são comuns aos dois níveis. O campo menor usa a escala menor natural. Por isso o quinto grau é menor. As questões de intervalo usam a grafia e o sentido ascendente dentro de uma oitava.

### Experimentos com o tutor

- Compare “Intervalo entre C e F#” e “Intervalo entre C e Gb”. A distância em semitons coincide, mas o número de letras muda.
- Compare “Campo harmônico de Dó maior” e “Campo harmônico de Lá menor”. Identifique o grau de Am em cada caso.
- Consulte “Modo D dórico”, “Acorde de Bb” ou “Acorde de F#m7”. Para acordes com sétima maior, use a cifra `Cmaj7`.

### Experimentos com áudio

Use trechos próprios de 1 a 60 segundos e até 12 MB. O navegador decodifica o formato suportado e envia PCM mono ao servidor local. O endpoint direto aceita WAV PCM de 16 bits, mono ou estéreo, entre 8 e 96 kHz. O aplicativo não arquiva os envios.

Comece com uma nota sustentada. Veja se ela aparece em primeiro lugar. Depois use um acorde isolado. Compare a cifra detectada com a consulta ao tutor. As barras representam o perfil de alturas relativo à classe mais forte, sem distinguir oitavas. O gráfico usa picos reais do sinal.

A análise usa espectro, perfis tonais e comparação com modelos de acordes. O andamento depende de ataques regulares. Ruído, harmônicos, inversões e trechos curtos podem confundir as estimativas. A correlação tonal não é uma probabilidade. O app omite classificações sem sinal suficiente e não identifica versos ou refrões.

## Testes e reprodução de falhas

Na pasta do repositório, com o ambiente ativado, execute

```sh
python -m unittest discover -s tests -v
```

Sem ativar o ambiente no Windows, use `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`. A suíte percorre todas as alternativas dos dois bancos, além de testar teoria, consultas, validação, HTTP e áudio sintético. Para verificar a sintaxe do cliente, use `node --check static/app.js` se tiver Node instalado.

Para reproduzir uma sessão, envie este JSON a `POST /treino` em `/docs`.

```json
{"tipo":"misto","nivel":"intermediario","quantidade":8,"semente":42}
```

Use de 1 a 8 questões. Com a mesma versão do banco e do Python, a semente fixa perguntas e ordem das alternativas. Sem ela, a seleção é aleatória. Envie o `id` de uma questão e o texto literal de uma opção no campo `resposta` a `POST /corrigir`. A correção é sem estado, adequada para prática pessoal. O cliente recebe as alturas sonoras para sintetizar as tríades, portanto o sistema não serve como avaliação supervisionada.

Para conferir a interface, faça um treino de cinco perguntas com um erro intencional, confira a revisão de uma pergunta e recarregue antes de respondê-la. Em um perfil novo, o histórico deve indicar 4/5. Verifique também a consulta de teoria, o teclado, a comparação de acordes e o envio de um WAV.

## Onde alterar

- `music_theory.py` calcula notas, intervalos, escalas, tríades e graus.
- `practice.py` reúne lições, questões, seleção e correção. Mantenha a ordem dos bancos ao comparar versões por semente.
- `chat_processor.py` interpreta consultas em português.
- `audio_analysis.py` analisa sinais. `audio_player.py` oferece notas isoladas em WAV.
- `main.py` expõe a API. `index.html` e `static/` formam o cliente, sem etapa de compilação.

A interface usa as rotas em português. Os antigos campos de estrutura e sugestões automáticas de progressão foram retirados da análise. Para uso em rede, avalie separadamente autenticação, limites de requisição e concorrência. A configuração padrão é local.
