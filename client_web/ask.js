'use strict';

const $ = id => document.getElementById(id);
const form = $('lookup-form');
const question = $('question');
let current = null;

const messages = {
  invalid_question: 'Enter a question of 1 to 500 characters.',
  timeout: 'The stock service took too long. Try again.',
  no_answer: 'No answer received. Try asking again.',
};

form.addEventListener('submit', async event => {
  event.preventDefault();
  current?.abort();
  const request = new AbortController();
  current = request;
  $('answer').hidden = true;
  $('answer-text').textContent = '';
  const query = question.value.trim();
  if (!query || query.length > 500) {
    $('status').textContent = messages.invalid_question;
    question.focus();
    return;
  }
  $('status').textContent = 'Checking stock…';
  try {
    const answer = await window.askHBntoryStock(query, {signal:request.signal});
    if (current !== request) return;
    $('answer-text').textContent = answer;
    $('answer').hidden = false;
    $('status').textContent = 'Answer ready.';
  } catch (err) {
    if (current !== request || err.code === 'cancelled') return;
    $('status').textContent = Object.hasOwn(messages, err.code) ? messages[err.code] :
      'Stock information is temporarily unavailable. Try again in a moment.';
  }
});

document.querySelectorAll('[data-question]').forEach(button => button.onclick = () => {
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
