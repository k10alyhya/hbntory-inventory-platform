(function (root) {
  'use strict';

  function createAuthApi(fetcher = root.fetch.bind(root)) {
    let token = null;

    async function request(path, init = {}) {
      const response = await fetcher(path, {
        ...init,
        credentials: 'same-origin',
        cache: 'no-store',
        headers: { Accept: 'application/json', ...init.headers },
      });
      const body = await response.json().catch(() => null);
      if (!response.ok) {
        const error = new Error('Authentication request failed.');
        error.status = response.status;
        error.code = body?.error === 'invalid_credentials' ? 'INVALID_CREDENTIALS' : body?.error;
        throw error;
      }
      return body;
    }

    async function refreshToken() {
      token = null;
      const body = await request('/api/auth/csrf');
      if (typeof body?.csrf_token !== 'string' || !body.csrf_token) {
        throw new Error('Missing CSRF token.');
      }
      token = body.csrf_token;
    }

    async function write(path, method, data) {
      if (!token) await refreshToken();

      const send = () => request(path, {
        method,
        headers: { 'X-CSRFToken': token, ...(data ? { 'Content-Type': 'application/json' } : {}) },
        ...(data ? { body: JSON.stringify(data) } : {}),
      });

      try {
        return await send();
      } catch (error) {
        if (error.status !== 400 || error.code !== 'csrf_failed') throw error;
        await refreshToken();
        return send();
      }
    }

    function readUser(user) {
      if (!Number.isInteger(user?.id) || typeof user?.username !== 'string' || !user.username.trim()) {
        throw new Error('Invalid session response.');
      }
      if (user.role === 'admin' && user.branch === null) return user;
      if (user.role === 'common' && Number.isInteger(user.branch?.id) &&
          typeof user.branch.name === 'string' && user.branch.name.trim()) return user;
      throw new Error('Invalid user role or branch.');
    }

    async function rotateAfterAuth() {
      // A successful login/logout already changed the server session.
      // If token refresh fails, the next POST fetches one before it runs.
      await refreshToken().catch(() => {});
    }

    return Object.freeze({
      prepare: refreshToken,
      requestApi(path, {method = 'GET', body} = {}) {
        if (!path.startsWith('/api/') || path.startsWith('/api/auth/')) throw new Error('Invalid API path.');
        if (method === 'GET') return request(path);
        if (['POST', 'PATCH', 'DELETE'].includes(method)) return write(path, method, body);
        throw new Error('Unsupported API method.');
      },
      async login(username, password) {
        const body = await write('/api/auth/login', 'POST', { username, password });
        await rotateAfterAuth();
        return readUser(body?.user);
      },
      async currentUser() {
        try {
          const body = await request('/api/auth/me');
          return readUser(body?.user);
        } catch (error) {
          if (error.status === 401) return null;
          throw error;
        }
      },
      async logout() {
        try { await write('/api/auth/logout', 'POST'); }
        catch (error) { if (error.status !== 401) throw error; }
        await rotateAfterAuth();
      },
    });
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = { createAuthApi };
  else root.createHBntoryAuthApi = createAuthApi;
})(globalThis);
