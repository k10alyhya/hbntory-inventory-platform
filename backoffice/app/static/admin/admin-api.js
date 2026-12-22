(function (root) {
  'use strict';

  const messages = {
    username_taken: 'This username is already in use.',
    branch_not_found: 'This branch is no longer available. Refresh and try again.',
    user_not_found: 'This account is no longer available. Refresh and try again.',
    forbidden: 'Only administrators can manage employee accounts.',
    unauthorized: 'Your session ended. Sign in again.',
    invalid_input: 'Check the username, branch and password requirements.',
  };

  function createAdminApi(api) {
    async function call(path, options) {
      try {
        return await api.requestApi(path, options);
      } catch (error) {
        const readable = new Error(
          Object.hasOwn(messages, error.code)
            ? messages[error.code]
            : 'Could not complete the request. Try again.',
        );
        readable.status = error.status;
        readable.code = error.code;
        throw readable;
      }
    }

    async function staffDirectory() {
      const [users, branches] = await Promise.all([call('/api/users'), call('/api/branches')]);
      if (!Array.isArray(users?.users) || !Array.isArray(branches?.branches)) {
        throw new Error('Could not read employee and branch lists.');
      }
      return {
        branches: Object.fromEntries(branches.branches.map(({ id, name }) => [id, name])),
        employees: users.users
          .filter((user) => user.role === 'common')
          .map(({ id, username, branch }) => ({ id, username, branch: branch?.id })),
      };
    }

    async function saveEmployee(id, fields, original = null) {
      const username = fields.username.trim();
      const branch = fields.branch;
      const password = fields.password || '';
      if (
        username.length < 3 ||
        username.length > 30 ||
        !Number.isSafeInteger(branch) ||
        branch <= 0 ||
        ((!id || password) && password.length < 8)
      ) {
        throw new Error(messages.invalid_input);
      }
      if (id && (!Number.isSafeInteger(id) || id < 1 || original?.id !== id))
        throw new Error(messages.user_not_found);
      const body = {};
      if (!id || username !== original.username) body.username = username;
      if (!id || branch !== original.branch) body.branch_id = branch;
      if (password) body.password = password;
      if (!Object.keys(body).length) return false;
      await call(id ? '/api/users/' + id : '/api/users', {
        method: id ? 'PATCH' : 'POST',
        body,
      });
      return true;
    }

    async function deactivateEmployee(id) {
      if (!Number.isSafeInteger(id) || id < 1) throw new Error(messages.user_not_found);
      await call('/api/users/' + id, { method: 'DELETE' });
    }

    return { staffDirectory, saveEmployee, deactivateEmployee };
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = { createAdminApi };
  else root.createHBntoryAdminApi = createAdminApi;
})(globalThis);
