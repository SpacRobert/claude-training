const chat = document.querySelector('#chat');
const form = document.querySelector('#composer');
const input = document.querySelector('#message');
const send = document.querySelector('#send');
const reset = document.querySelector('#reset');
let history = [];
let busy = false;

const uploadButton = document.querySelector('#upload-button');
const pdfFile = document.querySelector('#pdf-file');
const uploadStatus = document.querySelector('#upload-status');
uploadButton.addEventListener('click', () => pdfFile.click());
pdfFile.addEventListener('change', async () => {
  const file = pdfFile.files[0];
  if (!file) return;
  if (file.size > 20 * 1024 * 1024) {
    uploadStatus.textContent = 'PDF-ul trebuie să aibă cel mult 20 MB.';
    pdfFile.value = '';
    return;
  }
  uploadButton.disabled = true;
  uploadStatus.textContent = 'Se procesează PDF-ul…';
  try {
    const response = await fetch('/ingest?filename=' + encodeURIComponent(file.name), {
      method: 'POST', headers: { 'Content-Type': 'application/pdf' }, body: file
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    uploadStatus.textContent = 'PDF procesat · ' + result.chunks + ' chunkuri · ID ' + result.id;
  } catch (error) {
    uploadStatus.textContent = 'Eroare upload: ' + error.message;
  } finally {
    uploadButton.disabled = false;
    pdfFile.value = '';
  }
});

if (!window.MathJax?.typesetPromise) {
  const notice = document.createElement('p');
  notice.className = 'renderer-notice';
  notice.textContent = 'MathJax nu s-a încărcat. Verifică accesul la internet și reîncarcă pagina.';
  form.before(notice);
}

function escapeHtml(text) {
  const element = document.createElement('span');
  element.textContent = text;
  return element.innerHTML;
}

async function renderMarkdown(element, text) {
  if (!window.marked || !window.DOMPurify) {
    element.textContent = text;
    return;
  }
  // Preserve TeX before Markdown processes backslashes and punctuation.
  const formulas = [];
  const pattern = /(\x60\x60\x60[\s\S]*?\x60\x60\x60|\x60[^\x60\n]*\x60)|(\$\$[\s\S]+?\$\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|\$(?!\$)[^$\n]+?\$)/g;
  const protectedText = text.replace(pattern, (match, code, math) => {
    if (code) return code;
    const token = 'MATHFORMULA' + formulas.length + 'ENDTOKEN';
    formulas.push(math);
    return token;
  });
  let html = marked.parse(protectedText);
  formulas.forEach((formula, index) => {
    html = html.replaceAll('MATHFORMULA' + index + 'ENDTOKEN', escapeHtml(formula));
  });
  element.innerHTML = DOMPurify.sanitize(html);
  if (window.MathJax && MathJax.typesetPromise) {
    await MathJax.startup.promise;
    await MathJax.typesetPromise([element]);
  }
}

async function bubble(role, text) {
  chat.querySelector('.welcome')?.remove();
  const box = document.createElement('article');
  box.className = 'bubble ' + role;
  const label = document.createElement('div');
  label.className = 'label';
  label.textContent = role === 'user' ? 'Tu' : 'Ollama';
  const body = document.createElement('div');
  body.className = 'body';
  box.append(label, body);
  chat.append(box);
  if (role === 'assistant') {
    await renderMarkdown(body, text);
    const source = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = 'Vezi textul original';
    const raw = document.createElement('pre');
    raw.textContent = text;
    source.append(summary, raw);
    box.append(source);
  } else {
    body.textContent = text;
  }
  chat.scrollTop = chat.scrollHeight;
  return box;
}

function setBusy(value) {
  busy = value;
  send.disabled = value;
  reset.disabled = value;
}

async function readEvents(response, handle) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    const lines = buffer.split('\n');
    buffer = lines.pop();
    for (const line of lines) {
      if (line.trim()) await handle(JSON.parse(line));
    }
    if (done) {
      if (buffer.trim()) await handle(JSON.parse(buffer));
      break;
    }
  }
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || busy) return;
  setBusy(true);
  input.value = '';
  await bubble('user', message);
  const live = document.createElement('article');
  live.className = 'bubble assistant';
  const status = document.createElement('div');
  status.className = 'label';
  status.textContent = 'Ollama se pregătește…';
  const progress = document.createElement('details');
  progress.hidden = true;
  const heading = document.createElement('summary');
  heading.textContent = 'Activitate';
  const activity = document.createElement('pre');
  progress.append(heading, activity);
  const thinkingPanel = document.createElement('details');
  thinkingPanel.hidden = true;
  const thinkingTitle = document.createElement('summary');
  thinkingTitle.textContent = 'Gândire model';
  const thinkingText = document.createElement('pre');
  thinkingPanel.append(thinkingTitle, thinkingText);
  const draft = document.createElement('div');
  draft.className = 'body live-draft';
  live.append(status, thinkingPanel, progress, draft);
  chat.append(live);
  let finished = false;
  let text = '';
  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, history })
    });
    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.error || 'Cerere eșuată.');
    }
    await readEvents(response, async item => {
      if (item.type === 'generating') {
        status.textContent = 'Ollama generează…';
        text = '';
        draft.textContent = '';
      } else if (item.type === 'thinking') {
        thinkingPanel.hidden = false;
        thinkingText.textContent += item.text;
        status.textContent = 'Ollama procesează…';
      } else if (item.type === 'retrieving') {
        status.textContent = 'Se caută fragmente în documente…';
      } else if (item.type === 'retrieval_results') {
        const details = document.createElement('details');
        const title = document.createElement('summary');
        title.textContent = 'Rezultate căutare · prag ' + item.max_distance;
        const list = document.createElement('ol');
        for (const candidate of item.candidates) {
          const row = document.createElement('li');
          row.textContent = candidate.filename + ' · ' + (candidate.section || 'Fără secțiune')
            + ' · distanță ' + candidate.distance.toFixed(4)
            + (candidate.accepted ? ' · inclus' : ' · filtrat');
          list.append(row);
        }
        details.append(title, list);
        live.append(details);
      } else if (item.type === 'content') {
        text += item.text;
        draft.textContent = text;
        status.textContent = 'Ollama răspunde…';
      } else if (item.type === 'tool_start') {
        progress.hidden = false;
        activity.textContent += '\nApel ' + item.name + '(' + JSON.stringify(item.arguments) + ')\n';
        status.textContent = 'Se execută ' + item.name + '…';
      } else if (item.type === 'tool_result') {
        activity.textContent += 'Rezultat ' + item.name + ' = ' + item.result + '\n';
      } else if (item.type === 'error') {
        throw new Error(item.error);
      } else if (item.type === 'done') {
        finished = true;
        history = item.history;
        status.textContent = 'Ollama';
        draft.classList.remove('live-draft');
        await renderMarkdown(draft, item.answer);
        if (item.sources?.length) {
          const sources = document.createElement('details');
          const title = document.createElement('summary');
          title.textContent = 'Surse din documente';
          const list = document.createElement('ol');
          for (const source of item.sources) {
            const row = document.createElement('li');
            row.textContent = source.filename + ' · pagini ' + source.page_start + '–' + source.page_end;
            list.append(row);
          }
          sources.append(title, list);
          live.append(sources);
        }
        const source = document.createElement('details');
        const summary = document.createElement('summary');
        summary.textContent = 'Vezi textul original';
        const raw = document.createElement('pre');
        raw.textContent = item.answer;
        source.append(summary, raw);
        live.append(source);
      }
      chat.scrollTop = chat.scrollHeight;
    });
    if (!finished) throw new Error('Fluxul s-a întrerupt înainte de răspunsul final.');
  } catch (error) {
    status.textContent = 'Eroare';
    draft.textContent = error.message;
  } finally {
    setBusy(false);
    input.focus();
  }
});

input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});

reset.addEventListener('click', () => {
  history = [];
  if (window.MathJax?.typesetClear) MathJax.typesetClear([chat]);
  chat.replaceChildren();
  const welcome = document.createElement('div');
  welcome.className = 'welcome';
  welcome.textContent = 'Scrie un exercițiu pentru a începe.';
  chat.append(welcome);
  input.focus();
});
