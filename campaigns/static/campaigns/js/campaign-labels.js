/**
 * Campaign Labels Loader for Django Admin
 * Fetches labels from Metabase Wikibase API directly in the browser
 * and replaces QIDs with human-readable labels in the campaign list.
 */

(function() {
  'use strict';

  const METABASE_API = 'https://metabase.wikibase.cloud/w/api.php';
  const BATCH_SIZE = 50;
  const LANGUAGES = ['en', 'pt-br', 'pt', 'es', 'sv'];

  function getQidCells() {
    return document.querySelectorAll('td.field-campaign_label');
  }

  function extractQids(cells) {
    const qids = [];
    cells.forEach(cell => {
      const text = cell.textContent.trim();
      if (text.match(/^Q\d+$/)) {
        qids.push(text);
      }
    });
    return qids;
  }

  function buildApiUrl(qids) {
    const url = new URL(METABASE_API);
    url.searchParams.set('action', 'wbgetentities');
    url.searchParams.set('format', 'json');
    url.searchParams.set('ids', qids.join('|'));
    url.searchParams.set('languages', LANGUAGES.join('|'));
    url.searchParams.set('props', 'labels');
    url.searchParams.set('origin', '*');
    url.searchParams.set('languagefallback', 'true');
    return url.toString();
  }

  function getLabelFromEntity(entity) {
    if (!entity || !entity.labels) return null;
    for (const lang of LANGUAGES) {
      if (entity.labels[lang]?.value) {
        return entity.labels[lang].value;
      }
    }
    for (const langData of Object.values(entity.labels)) {
      if (langData?.value) {
        return langData.value;
      }
    }
    return null;
  }

  function updateCells(cells, labels) {
    cells.forEach(cell => {
      const qid = cell.textContent.trim();
      if (labels[qid]) {
        cell.textContent = labels[qid];
      }
    });
  }

  async function fetchLabelsForBatch(batch) {
    const url = buildApiUrl(batch);
    try {
      const response = await fetch(url, {
        headers: {
          'User-Agent': 'CapacityExchangeAdmin (https://capx-backend.toolfoge.org)'
        }
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      const labels = {};
      for (const [qid, entity] of Object.entries(data.entities || {})) {
        const label = getLabelFromEntity(entity);
        labels[qid] = label || qid;
      }
      return labels;
    } catch (error) {
      console.warn('[CapX Campaign Labels] Failed to fetch batch:', error);
      const fallback = {};
      batch.forEach(qid => { fallback[qid] = qid; });
      return fallback;
    }
  }

  async function loadCampaignLabels() {
    const cells = getQidCells();
    if (cells.length === 0) return;
    const qids = extractQids(cells);
    if (qids.length === 0) return;
    for (let i = 0; i < qids.length; i += BATCH_SIZE) {
      const batch = qids.slice(i, i + BATCH_SIZE);
      const labels = await fetchLabelsForBatch(batch);
      updateCells(cells, labels);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadCampaignLabels);
  } else {
    loadCampaignLabels();
  }

  // Also handle Django admin's dynamic list updates (pagination, filtering)
  // Django admin uses jQuery and triggers 'change' on filters
  document.addEventListener('click', function(e) {
    if (e.target.closest('.paginator a, #changelist-filter a, input[name="_changelist_filters"]')) {
      // Small delay to let Django admin update the table
      setTimeout(loadCampaignLabels, 100);
    }
  });

  // Also listen for AJAX success if Django admin uses it
  if (window.$ && $.fn.dataTable) {
    $(document).on('draw.dt', function() {
      loadCampaignLabels();
    });
  }
})();
