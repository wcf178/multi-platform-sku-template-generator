import axios from 'axios';

const client = axios.create({
  baseURL: process.env.VUE_APP_API_BASE_URL || '',
  timeout: 20000,
});

export function fetchPlatforms() {
  return client.get('/api/platforms');
}

export function fetchConfigOptions() {
  return client.get('/api/config-options');
}

export function fetchTemplates(params) {
  return client.get('/api/templates', { params });
}

export function saveTemplate(data) {
  return client.post('/api/templates', data);
}

export function deleteTemplate(id) {
  return client.delete(`/api/templates/${id}`);
}

export function fetchTemplateFields(templateId) {
  return client.get(`/api/templates/${templateId}/fields`);
}

export function saveTemplateFields(templateId, fields) {
  return client.post(`/api/templates/${templateId}/fields`, { fields });
}

export function fetchMappings(params) {
  return client.get('/api/mappings', { params });
}

export function saveMapping(data) {
  return client.post('/api/mappings', data);
}

export function deleteMapping(id) {
  return client.delete(`/api/mappings/${id}`);
}

export function batchDeleteMappings(ids) {
  return client.post('/api/mappings/batch-delete', { ids });
}

export function fetchSkus() {
  return client.get('/api/skus');
}

export function generateTemplates(platforms) {
  return client.post('/api/generate', { platforms });
}

export function fetchJobs() {
  return client.get('/api/jobs');
}

export function downloadUrl(path) {
  return `${client.defaults.baseURL}${path}`;
}
