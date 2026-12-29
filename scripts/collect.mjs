#!/usr/bin/env node
// Local Lighthouse collector with cold-cache repeated runs.
// Free, offline-capable, no cloud quota. Requires Node 22+ and Chrome/Chromium.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {createRequire} from 'node:module';
import {fileURLToPath, pathToFileURL} from 'node:url';

const SKILL_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
let require = createRequire(import.meta.url);

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const key = a.slice(2);
    const val = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true;
    out[key] = val;
  }
  return out;
}

function percentile(values, p) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const idx = (sorted.length - 1) * p;
  const lo = Math.floor(idx), hi = Math.ceil(idx);
  return Math.round((sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo)) * 100) / 100;
}

function trimDetails(details, maxItems = 20) {
  if (!details || typeof details !== 'object') return details ?? null;
  const d = {};
  for (const [k, v] of Object.entries(details)) {
    if (k === 'items') {
      if (Array.isArray(v)) {
        d.items = v.slice(0, maxItems).map(it => trimDetails(it, 5));
      } else if (v && typeof v === 'object') {
        d.items = trimDetails(v, maxItems);
      } else {
        d.items = v;
      }
    } else if (typeof v === 'string' && v.length > 400) {
      d[k] = v.slice(0, 400) + '…';
    } else if (v && typeof v === 'object') {
      d[k] = trimDetails(v, maxItems);
    } else {
      d[k] = v;
    }
  }
  return d;
}

function compactLhr(lhr) {
  const audits = {};
  for (const [id, a] of Object.entries(lhr.audits || {})) {
    audits[id] = {
      id,
      title: a.title,
      score: a.score ?? null,
      scoreDisplayMode: a.scoreDisplayMode ?? null,
      numericValue: a.numericValue ?? null,
      displayValue: a.displayValue ?? null,
      explanation: a.explanation ? String(a.explanation).slice(0, 600) : null,
      details: trimDetails(a.details),
    };
  }
  return {
    fetchTime: lhr.fetchTime,
    requestedUrl: lhr.requestedUrl,
    finalUrl: lhr.finalUrl,
    lighthouseVersion: lhr.lighthouseVersion,
    userAgent: lhr.userAgent,
    environment: lhr.environment,
    configSettings: lhr.configSettings,
    runWarnings: lhr.runWarnings || [],
    categories: Object.fromEntries(Object.entries(lhr.categories || {}).map(([k, c]) => [k, {id: c.id, title: c.title, score: c.score}])),
    audits,
  };
}

const METRIC_KEYS = [
  'first-contentful-paint', 'largest-contentful-paint', 'speed-index',
  'total-blocking-time', 'cumulative-layout-shift', 'server-response-time',
  'interactive', 'max-potential-fid',
];

async function importFromPrefix(prefix, name) {
  const req = createRequire(path.join(prefix, 'package.json'));
  return import(pathToFileURL(req.resolve(name)).href);
}

async function tryLoadRuntime(prefix) {
  if (!prefix) {
    return {
      lighthouse: (await import('lighthouse')).default,
      chromeLauncher: await import('chrome-launcher'),
    };
  }
  return {
    lighthouse: (await importFromPrefix(prefix, 'lighthouse')).default,
    chromeLauncher: await importFromPrefix(prefix, 'chrome-launcher'),
  };
}

function installRuntime(prefix) {
  const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
  return spawnSync(
    npm,
    ['install', '--ignore-scripts', '--no-audit', '--no-fund', '--prefix', prefix],
    {cwd: prefix, encoding: 'utf8', timeout: 180000, stdio: ['ignore', 'pipe', 'pipe']},
  );
}

// Resolve declared runtime dependencies; install them automatically on first run if missing.
// Opt out with WPERF_NO_AUTO_INSTALL=1 (e.g. air-gapped environments).
async function ensureRuntime() {
  try {
    return {...(await tryLoadRuntime(null)), prefix: SKILL_ROOT};
  } catch (primaryErr) {
    if (process.env.WPERF_NO_AUTO_INSTALL === '1') {
      console.error('[wperf] 缺少 lighthouse/chrome-launcher 且已禁用自动安装（WPERF_NO_AUTO_INSTALL=1）。');
      console.error('[wperf] 请在 Skill 根目录执行 `npm install` 后重试。');
      console.error(primaryErr.message);
      process.exit(3);
    }
  }

  const cacheRoot = path.join(os.homedir(), '.cache', 'web-perf-audit-skill');
  const errors = [];
  for (const prefix of [SKILL_ROOT, cacheRoot]) {
    try {
      fs.mkdirSync(prefix, {recursive: true});
      if (!fs.existsSync(path.join(prefix, 'package.json'))) {
        fs.copyFileSync(path.join(SKILL_ROOT, 'package.json'), path.join(prefix, 'package.json'));
      }
      console.error(`[wperf] 未检测到 lighthouse/chrome-launcher，正在自动安装运行时依赖到 ${prefix} ...`);
      const res = installRuntime(prefix);
      if (res.error || res.status !== 0) {
        const detail = res.error ? res.error.message : (res.stderr || res.stdout || '').trim().slice(-600);
        errors.push(`${prefix}: ${detail}`);
        continue;
      }
      const loaded = await tryLoadRuntime(prefix);
      console.error('[wperf] 运行时依赖安装完成。');
      return {...loaded, prefix};
    } catch (err) {
      errors.push(`${prefix}: ${err.message}`);
    }
  }

  console.error('[wperf] 自动安装运行时依赖失败。请检查网络/npm 权限，或在 Skill 根目录手动执行 `npm install`；');
  console.error('[wperf] 如需关闭自动安装，设置 WPERF_NO_AUTO_INSTALL=1。');
  for (const e of errors) console.error('  - ' + e);
  process.exit(3);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const url = args.url;
  if (!url || url === true) {
    console.error('Usage: node scripts/collect.mjs --url <URL> [--runs 3] [--form-factor mobile|desktop] [--out collect.json]');
    process.exit(2);
  }
  const runs = Math.max(1, Math.min(20, parseInt(args.runs || '3', 10)));
  const formFactor = args['form-factor'] === 'desktop' ? 'desktop' : 'mobile';
  const outPath = args.out || path.resolve('collect.json');
  const throttlingMethod = args['throttling-method'] || 'simulate';

  const {lighthouse, chromeLauncher, prefix} = await ensureRuntime();
  require = createRequire(path.join(prefix, 'package.json'));

  let config = undefined;
  if (formFactor === 'desktop') {
    const cfgPath = require.resolve('lighthouse/core/config/lr-desktop-config.js');
    config = (await import(pathToFileURL(cfgPath).href)).default;
  }

  const defaultFlags = ['--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu'];
  const extraFlags = typeof args['chrome-flags'] === 'string' ? args['chrome-flags'].split(/\s+/).filter(Boolean) : [];
  let chrome;
  try {
    chrome = await chromeLauncher.launch({
      chromePath: process.env.CHROME_PATH || undefined,
      chromeFlags: [...defaultFlags, ...extraFlags],
    });
  } catch (err) {
    console.error('Failed to launch Chrome. Set CHROME_PATH to your Chrome/Chromium binary.');
    console.error(err.message);
    process.exit(4);
  }

  const collectedRuns = [];
  const fatalWarnings = [];
  try {
    for (let i = 1; i <= runs; i++) {
      const flags = {
        port: chrome.port,
        output: 'json',
        logLevel: 'error',
        onlyCategories: ['performance'],
        formFactor,
        throttlingMethod,
        disableStorageReset: false,
        maxWaitForLoad: parseInt(args['max-wait-for-load'] || '45000', 10),
        extraHeaders: args['extra-headers'] ? JSON.parse(fs.readFileSync(args['extra-headers'], 'utf8')) : undefined,
      };
      if (args['cpu-slowdown']) {
        flags.throttling = {cpuSlowdownMultiplier: parseFloat(args['cpu-slowdown'])};
      }
      const result = await lighthouse(url, flags, config);
      if (!result || !result.lhr) throw new Error('Lighthouse returned no LHR');
      collectedRuns.push({index: i, lhr: compactLhr(result.lhr)});
      process.stderr.write(`run ${i}/${runs}: score=${result.lhr.categories?.performance?.score ?? 'n/a'}\n`);
      if (result.lhr.runWarnings?.length) fatalWarnings.push(...result.lhr.runWarnings.map(w => `run ${i}: ${w}`));
    }
  } finally {
    await chrome.kill();
  }

  const metricSummary = {};
  for (const key of METRIC_KEYS) {
    const values = collectedRuns.map(r => r.lhr.audits[key]?.numericValue).filter(v => typeof v === 'number' && Number.isFinite(v));
    if (values.length) {
      metricSummary[key] = {count: values.length, values, p50: percentile(values, 0.5), p75: percentile(values, 0.75)};
    }
  }
  const scores = collectedRuns.map(r => r.lhr.categories?.performance?.score).filter(v => typeof v === 'number');
  const first = collectedRuns[0].lhr;
  const profile = {
    formFactor,
    throttlingMethod,
    runs,
    coldCache: true,
    lighthouseVersion: first.lighthouseVersion,
    emulatedFormFactor: first.configSettings?.emulatedFormFactor ?? formFactor,
    throttling: first.configSettings?.throttling ?? null,
    screenEmulation: first.configSettings?.screenEmulation ?? null,
    benchmarkIndex: first.environment?.benchmarkIndex ?? null,
    targetDescription: formFactor === 'mobile'
      ? 'Lighthouse 移动模拟（默认 Moto G Power 档 / Slow 4G 模拟 / 4x CPU 降速，Lantern 估算，非真实设备实测）'
      : 'Lighthouse 桌面模拟（默认 1350×940 / Desktop Dense 4G 模拟，Lantern 估算，非真实设备实测）',
    note: '实验室数据；与 CrUX 真实用户数据分开呈现，不可相互替代。',
  };

  const payload = {
    schema: 'wperf-collect-1.0',
    url,
    finalUrl: first.finalUrl,
    collectedAt: new Date().toISOString(),
    profile,
    score_summary: {values: scores, p50: percentile(scores, 0.5), p75: percentile(scores, 0.75)},
    metrics_summary: metricSummary,
    run_warnings: [...new Set(fatalWarnings)],
    runs: collectedRuns,
  };
  fs.mkdirSync(path.dirname(path.resolve(outPath)), {recursive: true});
  fs.writeFileSync(path.resolve(outPath), JSON.stringify(payload, null, 2), 'utf8');
  console.log(`collected ${runs} run(s) -> ${path.resolve(outPath)}`);
}

main().catch(err => {
  console.error('collect failed:', err.message);
  process.exit(1);
});
