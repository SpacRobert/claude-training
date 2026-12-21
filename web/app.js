const chat = document.querySelector('#chat');
const form = document.querySelector('#composer');
const input = document.querySelector('#message');
const send = document.querySelector('#send');
const reset = document.querySelector('#reset');
let history = [];
let busy = false;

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

form.addEventListener('submit', async event => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || busy) return;
  setBusy(true);
  input.value = '';
  await bubble('user', message);
  const pending = document.createElement('div');
  pending.className = 'welcome';
  pending.textContent = 'Ollama răspunde…';
  chat.append(pending);
  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, history })
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Cerere eșuată.');
    history = data.history;
    pending.remove();
    await bubble('assistant', data.answer);
  } catch (error) {
    pending.remove();
    await bubble('assistant', 'Eroare: ' + error.message);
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
