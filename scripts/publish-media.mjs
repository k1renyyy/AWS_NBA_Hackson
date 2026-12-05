import { readFile, writeFile, rename, lstat } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { resolve, dirname, basename } from 'node:path';
import { fileURLToPath } from 'node:url';
import { put, head, BlobNotFoundError } from '@vercel/blob';
import { EnvHttpProxyAgent, setGlobalDispatcher } from 'undici';

// The publishing SDK uses undici; respect the operator's existing network proxy.
if (process.env.HTTPS_PROXY || process.env.HTTP_PROXY || process.env.https_proxy || process.env.http_proxy) {
  setGlobalDispatcher(new EnvHttpProxyAgent());
}

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const manifestPath = resolve(root, 'deploy/media-manifest.json');
const manifest = JSON.parse(await readFile(manifestPath, 'utf8'));
const token = process.env.BLOB_READ_WRITE_TOKEN;
if (!token) throw new Error('Run vercel env pull .env.local before publishing media. Never commit that file.');

// Preflight the complete local batch before uploading or changing the manifest.
const batch = await Promise.all(manifest.media.map(async entry => {
  if (!/^(assets\/|data\/)[a-zA-Z0-9_./-]+$/.test(entry.path) || entry.path.split('/').includes('..')) {
    throw new Error(`Invalid media path: ${entry.path}`);
  }
  const localPath = resolve(root, 'FrontEnd/interface', entry.path);
  const stat = await lstat(localPath);
  if (!stat.isFile() || stat.isSymbolicLink()) throw new Error(`Expected a regular file: ${entry.path}`);
  const body = await readFile(localPath);
  return { entry, body, bytes: body.length, sha256: createHash('sha256').update(body).digest('hex') };
}));

const updated = [];
for (const { entry, body, sha256, bytes } of batch) {
  const pathname = `releases/${sha256}/${basename(entry.path)}`;
  let blob;
  try {
    blob = await head(pathname, { token });
    if (blob.size !== bytes) throw new Error(`Existing object has an unexpected size: ${entry.path}`);
  } catch (error) {
    if (!(error instanceof BlobNotFoundError)) throw error;
    const contentType = entry.path.endsWith('.mp4') ? 'video/mp4' : entry.path.endsWith('.png') ? 'image/png' : 'application/json';
    blob = await put(pathname, body, {
      token, access: 'public', addRandomSuffix: false, allowOverwrite: false,
      multipart: bytes > 5 * 1024 * 1024, contentType, cacheControlMaxAge: 31536000,
    });
  }
  // The build independently checks every downloaded byte before allowing a release.
  updated.push({ path: entry.path, url: blob.url, sha256, bytes });
  console.log(`Published ${entry.path} (${bytes} bytes, ${sha256.slice(0, 12)})`);
}
const output = JSON.stringify({ ...manifest, media: updated }, null, 2) + '\n';
await writeFile(`${manifestPath}.tmp`, output);
await rename(`${manifestPath}.tmp`, manifestPath);
console.log('Media manifest updated. Run npm run build, then commit the manifest with the matching page changes.');
