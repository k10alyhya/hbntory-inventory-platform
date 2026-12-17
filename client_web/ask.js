'use strict';

const $ = id => document.getElementById(id);
const form = $('lookup-form');
const question = $('question');
const submit = $('submit-question');
const examples = document.querySelectorAll('[data-question]');
const status = $('status');
let pending = false;

function setPending(value) {
  pending = value;
  submit.disabled = value;
  examples.forEach(button => { button.disabled = value; });
}

const messages = {
  invalid_question: 'Enter a question of 1 to 500 characters.',
  timeout: 'The stock service took too long. Try again.',
  no_answer: 'No answer received. Try asking again.',
};

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (pending) return;
  $('answer').hidden = true;
  $('answer-text').textContent = '';
  const query = question.value.trim();
  if (!query || query.length > 500) {
    status.textContent = messages.invalid_question;
    question.focus();
    return;
  }
  setPending(true);
  status.textContent = 'Checking stock…';
  const slowHint = setTimeout(() => {
    status.textContent = 'Still checking. The first answer can take a couple of minutes.';
  }, 10000);
  try {
    const answer = await window.askHBntoryStock(query);
    $('answer-text').textContent = answer;
    $('answer').hidden = false;
    status.textContent = 'Answer ready.';
  } catch (err) {
    status.textContent = Object.hasOwn(messages, err.code) ? messages[err.code] :
      'Stock information is temporarily unavailable. Try again in a moment.';
  } finally {
    clearTimeout(slowHint);
    setPending(false);
  }
});

examples.forEach(button => button.onclick = () => {
  if (pending) return;
  question.value = button.dataset.question;
  form.requestSubmit();
});

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('theme').textContent = theme === 'dark' ? 'Light mode' : 'Dark mode';
  $('search-icon').src = theme === 'dark' ? './assets/lookup-dark-icon-search.svg' : './assets/lookup-icon-search.svg';
  try { localStorage.setItem('hbntory.theme', theme); } catch {}
}
let theme = 'light';
try { if (localStorage.getItem('hbntory.theme') === 'dark') theme = 'dark'; } catch {}
applyTheme(theme);
$('theme').onclick = () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
