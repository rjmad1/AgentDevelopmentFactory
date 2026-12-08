#!/usr/bin/env node
/**
 * Zero-Dependency CycloneDX 1.5 SBOM Generator for Agent Development Factory.
 * Parses package.json and requirements.txt to emit reports/sbom.cdx.json.
 */

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');

const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf-8'));
const reqPath = path.join(ROOT, 'requirements.txt');
const reqLines = fs.existsSync(reqPath) ? fs.readFileSync(reqPath, 'utf-8').split(/\r?\n/) : [];

const components = [];

for (const [scope, deps] of [['runtime', pkg.dependencies || {}], ['dev', pkg.devDependencies || {}]]) {
  for (const [name, version] of Object.entries(deps)) {
    components.push({
      type: 'library',
      name,
      version: String(version),
      scope: scope === 'runtime' ? 'required' : 'optional',
      purl: `pkg:npm/${name.replace('@', '%40')}@${String(version).replace(/^[\^~]/, '')}`,
    });
  }
}

for (const raw of reqLines) {
  const line = raw.split('#')[0].trim();
  if (!line) continue;
  const m = line.match(/^([A-Za-z0-9_.\-\[\]]+)\s*([><=!~]+.*)?$/);
  if (!m) continue;
  const name = m[1].trim();
  const ver = (m[2] || 'unspecified').trim();
  components.push({
    type: 'library',
    name,
    version: ver,
    scope: 'required',
    purl: `pkg:pypi/${name.toLowerCase()}@${ver.replace(/^[><=!~]+/, '')}`,
  });
}

const sbom = {
  bomFormat: 'CycloneDX',
  specVersion: '1.5',
  serialNumber: `urn:uuid:${crypto.randomUUID()}`,
  version: 1,
  metadata: {
    timestamp: new Date().toISOString(),
    component: {
      type: 'application',
      name: pkg.name,
      version: pkg.version,
      licenses: [{ license: { id: 'MIT' } }],
    },
  },
  components,
};

const outDir = path.join(ROOT, 'reports');
fs.mkdirSync(outDir, { recursive: true });
const outPath = path.join(outDir, 'sbom.cdx.json');
fs.writeFileSync(outPath, JSON.stringify(sbom, null, 2) + '\n', 'utf-8');
console.log(`[SBOM] Generated CycloneDX 1.5 SBOM (${components.length} components) -> ${outPath}`);
