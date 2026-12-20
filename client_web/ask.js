'use strict';

const MAX_QUESTION_LENGTH = 500;
const SLOW_HINT_DELAY_MS = 10000;

const form = document.getElementById('lookup-form');
const questionInput = document.getElementById('question');
const submitButton = document.getElementById('submit-question');
const exampleButtons = document.querySelectorAll('[data-question]');
const statusMessage = document.getElementById('status');
const answerPanel = document.getElementById('answer');
const answerText = document.getElementById('answer-text');
const themeButton = document.getElementById('theme');
const searchIcon = document.getElementById('search-icon');

const errorMessages = {
  invalid_question: 'Enter a question of 1 to 500 characters.',
  timeout: 'The stock service took too long. Try again.',
  no_answer: 'No answer received. Try asking again.',
};

let requestPending = false;

function setRequestPending(isPending) {
  requestPending = isPending;
  submitButton.disabled = isPending;
  exampleButtons.forEach(button => {
    button.disabled = isPending;
  });
}

function showError(error) {
  const code = error.code;
  statusMessage.textContent = Object.hasOwn(errorMessages, code)
    ? errorMessages[code]
    : 'Stock information is temporarily unavailable. Try again in a moment.';
}

async function handleQuestionSubmit(event) {
  event.preventDefault();
  if (requestPending) return;

  answerPanel.hidden = true;
  answerText.textContent = '';
  const question = questionInput.value.trim();
  if (!question || question.length > MAX_QUESTION_LENGTH) {
    statusMessage.textContent = errorMessages.invalid_question;
    questionInput.focus();
    return;
  }

  setRequestPending(true);
  statusMessage.textContent = 'Checking stock…';

  const slowHint = setTimeout(() => {
    statusMessage.textContent = 'Still checking. The first answer can take a couple of minutes.';
  }, SLOW_HINT_DELAY_MS);

  try {
    answerText.textContent = await window.askHBntoryStock(question);
    answerPanel.hidden = false;
    statusMessage.textContent = 'Answer ready.';
  } catch (error) {
    showError(error);
  } finally {
    clearTimeout(slowHint);
    setRequestPending(false);
  }
}

function applyTheme(theme) {
  const isDark = theme === 'dark';
  document.documentElement.dataset.theme = theme;
  themeButton.textContent = isDark ? 'Light mode' : 'Dark mode';
  searchIcon.src = isDark
    ? './assets/lookup-dark-icon-search.svg'
    : './assets/lookup-icon-search.svg';

  try {
    localStorage.setItem('hbntory.theme', theme);
  } catch {
    // The theme still works if the browser blocks storage.
  }
}

function getSavedTheme() {
  try {
    return localStorage.getItem('hbntory.theme') === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

form.addEventListener('submit', handleQuestionSubmit);

exampleButtons.forEach(button => {
  button.addEventListener('click', () => {
    if (requestPending) return;
    questionInput.value = button.dataset.question;
    form.requestSubmit();
  });
});

applyTheme(getSavedTheme());

themeButton.addEventListener('click', () => {
  const isDark = document.documentElement.dataset.theme === 'dark';
  applyTheme(isDark ? 'light' : 'dark');
});
