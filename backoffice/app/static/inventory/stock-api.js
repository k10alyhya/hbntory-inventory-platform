(function (root) {
  'use strict';

  function createStockApi(authApi) {
    function skuPath(sku) {
      if (typeof sku !== 'string' || !sku.trim()) throw new Error('Enter a SKU.');
      return '/api/stock/' + encodeURIComponent(sku.trim());
    }

    function stockItem(body) {
      if (
        typeof body?.sku !== 'string' ||
        !body.sku.trim() ||
        !Number.isSafeInteger(body.quantity) ||
        body.quantity < 0
      ) {
        throw new Error('Invalid stock response.');
      }
      return { sku: body.sku, quantity: body.quantity };
    }

    function catalogName(body) {
      if (typeof body?.name !== 'string' || !body.name.trim())
        throw new Error('Invalid product name.');
      return body.name;
    }

    async function listStock() {
      const body = await authApi.requestApi('/api/stock');
      if (
        !Number.isSafeInteger(body?.branch?.id) ||
        typeof body?.branch?.name !== 'string' ||
        !body.branch.name.trim() ||
        typeof body.names_available !== 'boolean' ||
        !Array.isArray(body.items)
      ) {
        throw new Error('Invalid stock list.');
      }
      return {
        branch: body.branch,
        namesAvailable: body.names_available,
        items: body.items.map((item) => ({
          ...stockItem(item),
          name: body.names_available ? catalogName(item) : null,
        })),
      };
    }

    async function checkSku(sku) {
      const path = skuPath(sku);
      let body;
      try {
        body = await authApi.requestApi(path);
      } catch (error) {
        if (error.status === 404 && error.code === 'product_not_found')
          return { state: 'not_found' };
        throw error;
      }
      const item = stockItem(body);
      if (body.name_available === false)
        return { ...item, state: 'catalog_unavailable', name: null };
      if (body.name_available !== true) throw new Error('Invalid catalog status.');
      return { ...item, state: 'found', name: catalogName(body) };
    }

    async function adjust(sku, action, quantity) {
      if (action !== 'add' && action !== 'remove') throw new Error('Choose add or remove.');
      if (!Number.isSafeInteger(quantity) || quantity < 1)
        throw new Error('Enter a positive whole number.');
      const body = await authApi.requestApi(skuPath(sku) + '/' + action, {
        method: 'POST',
        body: { quantity },
      });
      return stockItem(body);
    }

    return { listStock, checkSku, adjust };
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = { createStockApi };
  else root.createHBntoryStockApi = createStockApi;
})(globalThis);
