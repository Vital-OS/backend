// Product releases always use the independent Firebase project.
if (process.env.GCLOUD_PROJECT !== 'vitalos-prod') {
  console.error('Product Functions require --project vitalos-prod.');
  process.exit(1);
}
console.log('Product Functions target verified: vitalos-prod (backend source).');
