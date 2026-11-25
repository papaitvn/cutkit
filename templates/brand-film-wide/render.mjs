#!/usr/bin/env node
// brand-film-wide — render a cutkit plan.json (16:9 long-form editorial documentary) with Remotion.
// Copied from templates/doc-concrete-short/render.mjs (same contract, same pinned Remotion 4.0.484).
//
//   node templates/brand-film-wide/render.mjs <plan.json> <out.mp4> [--no-bgm] [--keep-stage]
//        [--frames=a-b] [--concurrency=N] [--scale=s]
//
// - installs dependencies on first run (npm ci from the pinned lockfile)
// - hard-links (or copies) the plan's media + brand files into a per-render staging public/ dir
// - bundles once, renders with `npx remotion render`; with a music track it also writes
//   <out>_noBGM.mp4 (same picture + voice + sfx, no music). --no-bgm renders only <out> without music.
// Works from any cwd. Never uploads anything.
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const TEMPLATE = path.dirname(fileURLToPath(import.meta.url));
const DUNG_ROOT = path.resolve(TEMPLATE, '..', '..');
const COMP = 'BrandFilmWide';

const die = (m) => {
  console.error(`✖ ${m}`);
  process.exit(1);
};
const log = (m) => console.log(`[brand-film-wide] ${m}`);

// ── args ──
const args = process.argv.slice(2);
const pos = args.filter((a) => !a.startsWith('--'));
const flags = new Set(args.filter((a) => a.startsWith('--') && !a.includes('=')));
const kv = Object.fromEntries(args.filter((a) => a.startsWith('--') && a.includes('=')).map((a) => a.slice(2).split(/=(.*)/s).slice(0, 2)));
if (pos.length < 2) die('usage: node render.mjs <plan.json> <out.mp4> [--no-bgm] [--keep-stage] [--frames=a-b] [--concurrency=N] [--scale=s]');
const planPath = path.resolve(pos[0]);
const outPath = path.resolve(pos[1]);
const noBgm = flags.has('--no-bgm');
if (!fs.existsSync(planPath)) die(`plan not found: ${planPath}`);

const run = (cmd, argv, opts = {}) => {
  const r = spawnSync(cmd, argv, { cwd: TEMPLATE, stdio: 'inherit', ...opts });
  if (r.status !== 0) die(`${cmd} ${argv.slice(0, 3).join(' ')} … failed (exit ${r.status})`);
  return r;
};

// ── 1. dependencies (first run, or when the lockfile changed) ──
const lock = fs.readFileSync(path.join(TEMPLATE, 'package-lock.json'));
const lockHash = crypto.createHash('sha1').update(lock).digest('hex');
const marker = path.join(TEMPLATE, 'node_modules', '.brand-film-lock');
if (!fs.existsSync(path.join(TEMPLATE, 'node_modules', '.bin', 'remotion')) || !fs.existsSync(marker) || fs.readFileSync(marker, 'utf8') !== lockHash) {
  log('installing dependencies (npm ci, pinned lockfile)…');
  run('npm', ['ci', '--no-audit', '--no-fund']);
  fs.writeFileSync(marker, lockHash);
}

// ── 2. plan + brand ──
const plan = JSON.parse(fs.readFileSync(planPath, 'utf8'));
const workDir = path.dirname(planPath);
if (plan.template && plan.template !== 'brand-film-wide') log(`warning: plan.template is "${plan.template}", rendering with brand-film-wide anyway`);
if (!plan.format?.w || !plan.format?.h) die('plan.format.w/h missing');
// brand paths resolve against $CUTKIT_HOME (default ~/Cutkit), then the cutkit root (brands/_demo), then the plan folder
const CUTKIT_HOME = path.resolve((process.env.CUTKIT_HOME || path.join(os.homedir(), 'Cutkit')).replace(/^~(?=$|\/)/, os.homedir()));
const brandCandidates = plan.brand ? (path.isAbsolute(plan.brand) ? [plan.brand] : [path.resolve(CUTKIT_HOME, plan.brand), path.resolve(DUNG_ROOT, plan.brand), path.resolve(workDir, plan.brand)]) : [];
const brandPath = brandCandidates.find((p) => fs.existsSync(p));
if (!brandPath) die(`brand.json not found (plan.brand = ${plan.brand}; paths are relative to ${CUTKIT_HOME} or ${DUNG_ROOT})`);
const brand = JSON.parse(fs.readFileSync(brandPath, 'utf8'));
const brandDir = path.dirname(brandPath);

// ── 3. staging public/ ──
const slug = (plan.slug || path.basename(outPath, path.extname(outPath))).replace(/[^\w.-]+/g, '_');
const stage = path.join(path.dirname(outPath), `.stage-${slug}-${process.pid}`);
const pub = path.join(stage, 'public');
fs.rmSync(stage, { recursive: true, force: true });
fs.mkdirSync(pub, { recursive: true });
const staged = new Map();
let linkCount = 0;
let copyCount = 0;
const stageFile = (abs, sub) => {
  if (!fs.existsSync(abs)) die(`missing media: ${abs}`);
  const real = fs.realpathSync(abs);
  if (staged.has(real)) return staged.get(real);
  const rel = `${sub}/${String(staged.size).padStart(3, '0')}-${path.basename(real).replace(/[^\w.-]+/g, '_')}`;
  const dest = path.join(pub, rel);
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  try {
    fs.linkSync(real, dest);
    linkCount++;
  } catch {
    fs.copyFileSync(real, dest);
    copyCount++;
  }
  staged.set(real, rel);
  return rel;
};
const media = (p) => (p ? stageFile(path.resolve(workDir, p), 'media') : p);
for (const s of plan.shots ?? []) {
  s.src = media(s.src);
  for (const v of s.via ?? []) v.src = media(v.src);
}
const audio = plan.audio ?? {};
for (const v of audio.voice ?? []) v.src = media(v.src);
if (audio.music) audio.music.src = media(audio.music.src);
for (const s of audio.sfx ?? []) s.src = media(s.src);
const bfile = (p) => (p ? stageFile(path.resolve(brandDir, p), 'brand') : p);
brand.fonts = Object.fromEntries(Object.entries(brand.fonts ?? {}).map(([k, v]) => [k, bfile(v)]));
if (brand.logo) brand.logo = bfile(brand.logo);
if (brand.logoMark) brand.logoMark = bfile(brand.logoMark);
log(`staged ${staged.size} files (${linkCount} hard-linked, ${copyCount} copied) → ${pub}`);

// voice clips without a duration: probe them so the music ducks only under real speech
const probe = (abs) => {
  const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', abs], { encoding: 'utf8' });
  return r.status === 0 ? parseFloat(r.stdout) : NaN;
};
for (const v of audio.voice ?? []) {
  if (v.dur == null) {
    const d = probe(path.join(pub, v.src));
    if (isFinite(d)) v.dur = Math.max(0, d - (v.in ?? 0));
  }
}

// ── 4. warnings from the same model the composition uses ──
const emit = process.emitWarning;
process.emitWarning = (w, ...r) => (String(w).includes('Module type of') ? undefined : emit.call(process, w, ...r));
try {
  const { derive } = await import(pathToFileURL(path.join(TEMPLATE, 'src', 'model.ts')).href);
  const m = derive(plan);
  for (const w of m.warnings) console.warn(`⚠ ${w}`);
  log(`${plan.format.w}×${plan.format.h} @${m.fps} · ${m.total}f · ${m.shots.length} shots · ${m.captions.length} captions · ${m.chapters.length} chapters · ${m.interviews.length} lower thirds · ${m.quotes.length} quotes · ${m.stats.length} stats · ${m.places.length} places · ${m.brands.length} brand card`);
} catch (e) {
  console.warn(`⚠ could not pre-check the plan in node (${e.message}); rendering anyway`);
}

// ── 5. bundle once, render (and the no-BGM version) ──
fs.mkdirSync(path.dirname(outPath), { recursive: true });
const props = (bgm) => {
  const p = path.join(stage, bgm ? 'props.json' : 'props-nobgm.json');
  fs.writeFileSync(p, JSON.stringify({ plan, brand, bgm }));
  return p;
};
const bundleDir = path.join(stage, 'bundle');
log('bundling…');
run('npx', ['remotion', 'bundle', 'src/index.ts', `--public-dir=${pub}`, `--out-dir=${bundleDir}`, '--log=error']);
const passthrough = ['frames', 'concurrency', 'scale'].filter((k) => kv[k]).map((k) => `--${k}=${kv[k]}`);
const render = (out, bgm) => {
  log(`rendering ${path.basename(out)}${bgm ? '' : ' (no BGM)'}…`);
  run('npx', ['remotion', 'render', bundleDir, COMP, out, `--props=${props(bgm)}`, ...passthrough]);
};
const hasMusic = !!audio.music;
render(outPath, hasMusic && !noBgm);
let noBgmOut = null;
if (hasMusic && !noBgm) {
  noBgmOut = outPath.replace(/(\.[^.]+)?$/, (ext) => `_noBGM${ext || '.mp4'}`);
  render(noBgmOut, false);
}

if (!flags.has('--keep-stage')) fs.rmSync(stage, { recursive: true, force: true });
else log(`staging kept: ${stage}`);
log(`done → ${outPath}${noBgmOut ? `\n                       ${noBgmOut}` : ''}`);
