// Independent product release guard. No key strings are fetched or logged.
import { execFileSync } from 'node:child_process';
if (process.env.GCLOUD_PROJECT !== 'vitalos-prod') {
  console.error('Product Functions require --project vitalos-prod.');
  process.exit(1);
}
const gcloud = (args) => execFileSync('gcloud', args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 });
const services = gcloud(['services', 'list', '--enabled', '--project=vitalos-prod', '--format=value(config.name)']).trim().split(/\r?\n/);
if (services.includes('firebasevertexai.googleapis.com')) throw Error('Disable direct Firebase AI Logic before product release.');
const keys = JSON.parse(gcloud(['services', 'api-keys', 'list', '--project=vitalos-prod', '--format=json']));
if (!Array.isArray(keys) || !keys.length) throw Error('API key metadata missing.');
for (const key of keys) {
  const id = String(key.name || '').split('/').pop();
  const r = key.restrictions || {};
  if (!id || !Array.isArray(r.apiTargets) || !r.apiTargets.length) throw Error('Unrestricted API key.');
  if (!r.apiTargets.some(t => t.service === 'generativelanguage.googleapis.com')) continue;
  if (r.browserKeyRestrictions || r.androidKeyRestrictions || r.iosKeyRestrictions
      || /auto created by firebase/i.test(key.displayName || '')
      || !process.env.VOS_GEMINI_SERVER_KEY_ID || id !== process.env.VOS_GEMINI_SERVER_KEY_ID) {
    throw Error('Gemini API key is not an approved dedicated server key.');
  }
}
console.log('Product Functions target and AI metadata verified: vitalos-prod.');
