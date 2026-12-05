import { createHash } from 'node:crypto';
import { createWriteStream } from 'node:fs';
import { constants, copyFile, lstat, mkdir, mkdtemp, readFile, realpath, rename, rm } from 'node:fs/promises';
import path from 'node:path';
import { Readable, Transform } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';

const defaultRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const staticExtensions = new Set(['.html', '.css', '.js', '.json', '.svg', '.png', '.jpg', '.jpeg', '.webp', '.woff', '.woff2']);

class InvalidMediaError extends Error {}

function validatePath(value) {
  if (typeof value !== 'string' || !value || value.includes('\\') || value.includes(':') || value.includes('\0')) {
    throw new Error(`Invalid output path: ${String(value)}`);
  }
  if (value.split('/').some(part => !part || part.startsWith('.'))) {
    throw new Error(`Output paths must be relative and contain no hidden or traversal segments: ${value}`);
  }
  return value;
}

function validateManifest(manifest) {
  if (manifest.version !== 1 || !Array.isArray(manifest.staticFiles) || !manifest.staticFiles.length || !Array.isArray(manifest.media) || !manifest.media.length) {
    throw new Error('Expected a version 1 manifest with staticFiles and media arrays');
  }
  const destinations = new Set();
  const addPath = value => {
    const destination = validatePath(value);
    if (destinations.has(destination)) throw new Error(`Duplicate output path: ${destination}`);
    destinations.add(destination);
  };
  for (const file of manifest.staticFiles) {
    addPath(file);
    if (!staticExtensions.has(path.posix.extname(file))) throw new Error(`Unsupported static file: ${file}`);
  }
  for (const media of manifest.media) {
    addPath(media.path);
    if (!Number.isSafeInteger(media.bytes) || media.bytes <= 0 || !/^[a-f0-9]{64}$/i.test(media.sha256)) {
      throw new Error(`Missing valid byte length or SHA-256: ${media.path}`);
    }
    const url = new URL(media.url);
    if (url.protocol !== 'https:' || !/^[a-z0-9-]+\.public\.blob\.vercel-storage\.com$/i.test(url.hostname) || url.port || url.username || url.password || url.search || url.hash) {
      throw new Error(`Media must use a public, unsigned Vercel Blob URL: ${media.path}`);
    }
  }
}

async function checkedSource(root, relative) {
  let current = root;
  const parts = ['FrontEnd', 'interface', ...relative.split('/')];
  for (const [index, part] of parts.entries()) {
    current = path.join(current, part);
    const info = await lstat(current);
    if (info.isSymbolicLink()) throw new Error(`Symbolic links are not publishable: ${relative}`);
    if (index < parts.length - 1 ? !info.isDirectory() : !info.isFile()) {
      throw new Error(`Expected a regular static source file: ${relative}`);
    }
  }
  return current;
}

async function downloadMedia(media, destination, { fetchImpl, timeoutMs, attempts }) {
  const partial = `${destination}.part`;
  await mkdir(path.dirname(destination), { recursive: true });
  for (let attempt = 1; attempt <= attempts; attempt++) {
    const controller = new AbortController();
    try {
      const response = await fetchImpl(media.url, {
        redirect: 'error',
        credentials: 'omit',
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(timeoutMs)]),
      });
      if (response.status !== 200 || !response.body) {
        const message = `HTTP ${response.status} while downloading ${media.path}`;
        if (response.status >= 400 && response.status < 500 && response.status !== 429) throw new InvalidMediaError(message);
        throw new Error(message);
      }
      const length = response.headers.get('content-length');
      const encoding = response.headers.get('content-encoding');
      if (length !== null && (!encoding || encoding === 'identity') && Number(length) !== media.bytes) {
        throw new InvalidMediaError(`Content-Length mismatch: ${media.path}`);
      }
      let bytes = 0;
      const hash = createHash('sha256');
      const verifyStream = new Transform({
        transform(chunk, _encoding, callback) {
          bytes += chunk.length;
          if (bytes > media.bytes) return callback(new InvalidMediaError(`Media exceeds declared length: ${media.path}`));
          hash.update(chunk);
          callback(null, chunk);
        },
      });
      await pipeline(Readable.fromWeb(response.body), verifyStream, createWriteStream(partial, { flags: 'wx' }));
      if (bytes !== media.bytes || hash.digest('hex') !== media.sha256.toLowerCase()) {
        throw new InvalidMediaError(`Byte length or SHA-256 mismatch: ${media.path}`);
      }
      await rename(partial, destination);
      console.log(`Verified ${media.path} (${bytes} bytes)`);
      return;
    } catch (error) {
      await rm(partial, { force: true });
      if (error instanceof InvalidMediaError || attempt === attempts) {
        throw new Error(`Cannot publish ${media.path}: ${error.message}`, { cause: error });
      }
      console.warn(`Retrying ${media.path} (${attempt}/${attempts - 1})`);
      await delay(500 * attempt);
    } finally {
      controller.abort();
    }
  }
}

// Options allow isolated build fixtures; the CLI always uses this repository's manifest and dist.
export async function buildSite({ root = defaultRoot, manifestPath, fetchImpl = globalThis.fetch, timeoutMs = 180_000, attempts = 3 } = {}) {
  root = await realpath(root);
  const output = path.join(root, 'dist');
  // An unsuccessful build must never leave an older dist available for publication.
  await rm(output, { recursive: true, force: true });
  if (!Number.isInteger(attempts) || attempts < 1 || attempts > 3 || !Number.isSafeInteger(timeoutMs) || timeoutMs < 1) {
    throw new Error('Invalid download timeout or retry limit');
  }
  const manifest = JSON.parse(await readFile(manifestPath ?? path.join(root, 'deploy/media-manifest.json'), 'utf8'));
  validateManifest(manifest);
  const staging = await mkdtemp(path.join(root, '.site-build-'));
  try {
    for (const relative of manifest.staticFiles) {
      const source = await checkedSource(root, relative);
      const destination = path.join(staging, relative);
      await mkdir(path.dirname(destination), { recursive: true });
      await copyFile(source, destination, constants.COPYFILE_EXCL);
    }
    const pending = [...manifest.media];
    let firstError;
    // Await all workers before cleaning staging, including when one download fails.
    await Promise.all(Array.from({ length: Math.min(3, pending.length) }, async () => {
      while (!firstError && pending.length) {
        const media = pending.shift();
        try {
          await downloadMedia(media, path.join(staging, media.path), { fetchImpl, timeoutMs, attempts });
        } catch (error) {
          firstError ??= error;
        }
      }
    }));
    if (firstError) throw firstError;
    await rename(staging, output);
    const result = { output, files: manifest.staticFiles.length + manifest.media.length, mediaBytes: manifest.media.reduce((sum, item) => sum + item.bytes, 0) };
    console.log(`Published build output: ${result.files} files in ${output}`);
    return result;
  } finally {
    await rm(staging, { recursive: true, force: true });
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  buildSite().catch(error => {
    console.error(`Build failed: ${error.message}`);
    process.exitCode = 1;
  });
}
