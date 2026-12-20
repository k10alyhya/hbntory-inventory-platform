(function (root) {
  'use strict';

  function apiError(code) {
    return Object.assign(new Error(code), {code});
  }

  async function askStock(question, {fetcher = root.fetch.bind(root), signal, timeout = 180000} = {}) {
    const query = typeof question === 'string' ? question.trim() : '';
    if (!query || query.length > 500) throw apiError('invalid_question');
    if (signal?.aborted) throw apiError('cancelled');
    const controller = new AbortController();
    const abort = () => controller.abort();
    signal?.addEventListener('abort', abort, {once:true});
    let expired = false;
    const timer = setTimeout(() => { expired = true; abort(); }, timeout);
    try {
      const response = await fetcher('/api/ask', {
        method: 'POST',
        headers: {Accept:'application/json', 'Content-Type':'application/json'},
        credentials:'omit',
        cache:'no-store',
        body:JSON.stringify({question:query}),
        signal:controller.signal,
      });
      if (response.status === 400) throw apiError('invalid_question');
      if (!response.ok) throw apiError('unavailable');
      const body = await response.json();
      if (typeof body?.answer !== 'string' || !body.answer.trim()) throw apiError('no_answer');
      return body.answer.trim();
    } catch (err) {
      if (expired) throw apiError('timeout');
      if (signal?.aborted) throw apiError('cancelled');
      throw err;
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener('abort', abort);
    }
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = {askStock};
  else root.askHBntoryStock = askStock;
})(globalThis);
