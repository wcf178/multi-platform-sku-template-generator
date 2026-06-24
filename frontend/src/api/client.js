import axios from 'axios';

const client = axios.create({
  baseURL: process.env.VUE_APP_API_BASE_URL || '',
  timeout: 20000,
});

export function fetchPlatforms() {
  return client.get('/api/platforms');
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
