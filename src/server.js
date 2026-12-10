/**
 * Agent Development Factory — Native HTTP Bridge Server
 * Pure Node.js (node:http, node:fs, node:path) — Zero External Runtime Dependencies
 * Hosts the Material Design Hybrid UI and provides REST API endpoints.
 */

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFile, execFileSync } from 'node:child_process';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';

const execFileAsync = promisify(execFile);

function appendAuditEvent(storeDir, { projectId = null, revisionId = null, actor = 'system', eventType, payload = {} }) {
  try {
    fs.mkdirSync(storeDir, { recursive: true });
    const eventsPath = path.join(storeDir, 'check_events.jsonl');
    let prevHash = '0'.repeat(64);
    if (fs.existsSync(eventsPath)) {
      const existing = fs.readFileSync(eventsPath, 'utf-8').trim().split('\n').filter(Boolean);
      if (existing.length > 0) {
        try {
          const last = JSON.parse(existing[existing.length - 1]);
          prevHash = last.eventHash || prevHash;
        } catch {
          // ignore malformed trailing line
        }
      }
    }
    const event = {
      eventId: `evt_${crypto.randomBytes(6).toString('hex')}`,
      projectId,
      revisionId,
      actor,
      eventType,
      timestamp: new Date().toISOString(),
      payload,
      prevHash,
    };
    event.eventHash = crypto.createHash('sha256').update(JSON.stringify(event)).digest('hex');
    fs.appendFileSync(eventsPath, `${JSON.stringify(event)}\n`, 'utf-8');
    return event;
  } catch {
    return null;
  }
}
import {
  runDoctorCheck,
  triageSolutionComplexity,
  estimateTokenAndCostFeasibility,
  generateGuardrailPolicy,
  runAdversarialSecuritySuite,
  evaluateReleaseGates,
  assertRealFsContainment,
} from './core.js';
import { NeMoNistGuardrails } from './guardrails.js';
import { runRedTeamSuite } from './red_team.js';
import { defaultTracer } from './telemetry.js';
import { defaultScalingPool } from './scaling.js';
import { SelfHealingEngine } from './self_healing.js';
import { defaultSyncManager } from './sync.js';
import { BYOK_PROVIDERS, absorbApiKey, probeByokProviderLive, testByokPrompt } from './byok.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const projectRoot = path.resolve(__dirname, '..');
const uiDir = path.join(projectRoot, 'ui');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
};

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 10 * 1024 * 1024) {
        // 10MB limit
        reject(new Error('Payload too large'));
      }
    });
    req.on('end', () => {
      if (!raw) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch (err) {
        reject(new Error(`Invalid JSON payload: ${err.message}`));
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res, statusCode, data) {
  const payload = JSON.stringify(data, null, 2);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(payload),
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-ADF-HITL-Approval, X-ADF-Access-Token',
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'SAMEORIGIN',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
  });
  res.end(payload);
}

function sendText(res, statusCode, text) {
  res.writeHead(statusCode, {
    'Content-Type': 'text/plain; charset=utf-8',
    'Access-Control-Allow-Origin': '*',
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'SAMEORIGIN',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
  });
  res.end(text);
}

let serverRequestCounter = 0;
const serverBootTimestamp = Date.now();

// In-Memory IP Sliding Window Rate Limiter (Max 120 requests/minute for external clients)
const RATE_LIMIT_WINDOW_MS = 60 * 1000;
const RATE_LIMIT_MAX_REQUESTS = Number(process.env.ADF_RATE_LIMIT_MAX || 120);
const clientRequestMap = new Map();

function isRateLimited(clientIp, socketRemoteAddress = '') {
  // Loopback and internal testing requests are exempt
  if (process.env.NODE_ENV === 'test') {
    return false;
  }
  // SEC-02 Fix: Check socket peer address directly, never trust unverified client-supplied headers
  const peerIp = (socketRemoteAddress || '').replace(/^::ffff:/, '');
  if (
    peerIp === '127.0.0.1' ||
    peerIp === '::1' ||
    socketRemoteAddress === '::ffff:127.0.0.1'
  ) {
    return false;
  }
  const now = Date.now();
  const rateLimitKey = peerIp || clientIp;
  let clientRecord = clientRequestMap.get(rateLimitKey);
  if (!clientRecord || (now - clientRecord.windowStart) > RATE_LIMIT_WINDOW_MS) {
    clientRecord = { windowStart: now, count: 1 };
    clientRequestMap.set(rateLimitKey, clientRecord);
    return false;
  }
  clientRecord.count++;
  return clientRecord.count > RATE_LIMIT_MAX_REQUESTS;
}

export function createAppHandler(customStoreDir = null, options = {}) {
  const storeDir = customStoreDir || path.join(projectRoot, 'store');

  return async function requestHandler(req, res) {
    serverRequestCounter++;
    const parsedUrl = new URL(req.url, `http://${req.headers.host || 'localhost'}`);
    const pathname = parsedUrl.pathname;
    const method = req.method.toUpperCase();
    const peerIp = req.socket ? req.socket.remoteAddress : '';
    const forwarded = req.headers['x-forwarded-for'];
    const clientIp = (forwarded || peerIp || '127.0.0.1').split(',')[0].trim();

    // CORS preflight
    if (method === 'OPTIONS') {
      res.writeHead(204, {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type, Authorization, X-ADF-HITL-Approval, X-ADF-BYOK-Key, X-ADF-BYOK-Provider',
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'SAMEORIGIN',
      });
      res.end();
      return;
    }

    // Rate Limiting Protection (Anti-DDoS on remote exposure)
    if (isRateLimited(clientIp, peerIp)) {
      sendJson(res, 429, {
        status: 'RATE_LIMITED',
        error: 'Too many requests. Maximum 120 requests per minute allowed.',
        retryAfterSeconds: 60,
      });
      return;
    }

    // GET /api/auth/status (Open Ecosystem Access — no login required)
    if (pathname === '/api/auth/status' && method === 'GET') {
      sendJson(res, 200, {
        authRequired: false,
        openAccess: true,
        service: 'adf-control-plane',
        timestamp: new Date().toISOString(),
      });
      return;
    }

    // GET /api/byok/providers (Guided BYOK provider catalog & procurement links)
    if (pathname === '/api/byok/providers' && method === 'GET') {
      sendJson(res, 200, {
        providers: BYOK_PROVIDERS.map(({ modelsEndpoint, ...pub }) => pub),
        browserLocalStorageOnly: true,
      });
      return;
    }

    // POST /api/byok/verify (Absorbs raw key or .env snippet, masks secret, optionally probes /models)
    if (pathname === '/api/byok/verify' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const rawInput = body.rawInput || req.headers['x-adf-byok-key'] || '';
        const preferredProvider = body.provider || req.headers['x-adf-byok-provider'] || 'gemini';
        const absorbed = absorbApiKey(rawInput, preferredProvider);

        if (!absorbed.valid) {
          sendJson(res, 400, {
            valid: false,
            provider: absorbed.provider,
            message: absorbed.message,
          });
          return;
        }

        let liveResult = { liveVerified: false, liveStatus: 'FORMAT_VALIDATED' };
        if (body.liveCheck && absorbed.cleanKey) {
          liveResult = await probeByokProviderLive(absorbed);
        }

        sendJson(res, 200, {
          valid: true,
          provider: absorbed.provider,
          providerName: absorbed.providerName,
          envVarName: absorbed.envVarName,
          maskedKey: absorbed.maskedKey,
          message: absorbed.message,
          liveVerified: liveResult.liveVerified,
          liveStatus: liveResult.liveStatus,
        });
      } catch (err) {
        sendJson(res, 400, { valid: false, error: err.message });
      }
      return;
    }

    // POST /api/byok/test-prompt (Runs a minimal 10-token live smoke test against the user's BYOK key)
    if (pathname === '/api/byok/test-prompt' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const rawInput = body.rawInput || req.headers['x-adf-byok-key'] || '';
        const preferredProvider = body.provider || req.headers['x-adf-byok-provider'] || 'gemini';
        const absorbed = absorbApiKey(rawInput, preferredProvider);

        if (!absorbed.valid) {
          sendJson(res, 400, { ok: false, status: 'INVALID_KEY', sampleOutput: absorbed.message });
          return;
        }

        const testRes = await testByokPrompt(absorbed);
        sendJson(res, 200, {
          ok: testRes.ok,
          provider: absorbed.provider,
          providerName: absorbed.providerName,
          maskedKey: absorbed.maskedKey,
          latencyMs: testRes.latencyMs,
          sampleOutput: testRes.sampleOutput,
          status: testRes.status,
        });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: err.message });
      }
      return;
    }

    // ==========================================
    // REST API ENDPOINTS & SRE PROBES
    // ==========================================

    // GET /healthz (Kubernetes liveness probe)
    if ((pathname === '/healthz' || pathname === '/api/healthz') && method === 'GET') {
      sendJson(res, 200, {
        status: 'healthy',
        service: 'adf-control-plane',
        uptimeSeconds: Math.floor((Date.now() - serverBootTimestamp) / 1000),
        zeroSpendCeilingEnforced: true,
      });
      return;
    }

    // GET /readyz (Kubernetes readiness probe)
    if ((pathname === '/readyz' || pathname === '/api/readyz') && method === 'GET') {
      const scaleStatus = defaultScalingPool.getStatus();
      const cbState = scaleStatus.circuitBreaker ? scaleStatus.circuitBreaker.state : 'CLOSED';
      if (cbState === 'OPEN') {
        sendJson(res, 503, { status: 'not_ready', reason: 'circuit_breaker_open' });
        return;
      }
      sendJson(res, 200, {
        status: 'ready',
        service: 'adf-control-plane',
        uptimeSeconds: Math.floor((Date.now() - serverBootTimestamp) / 1000),
        circuitBreaker: cbState,
      });
      return;
    }

    // GET /metrics (Prometheus scrape exposition endpoint)
    if ((pathname === '/metrics' || pathname === '/api/metrics') && method === 'GET') {
      const scaleStatus = defaultScalingPool.getStatus();
      const uptimeSec = Math.floor((Date.now() - serverBootTimestamp) / 1000);
      const lines = [
        '# HELP agent_factory_http_requests_total Total HTTP requests handled',
        '# TYPE agent_factory_http_requests_total counter',
        `agent_factory_http_requests_total ${serverRequestCounter}`,
        '# HELP agent_factory_uptime_seconds Process uptime in seconds',
        '# TYPE agent_factory_uptime_seconds gauge',
        `agent_factory_uptime_seconds ${uptimeSec}`,
        '# HELP agent_factory_spend_ceiling_usd Spend ceiling in USD',
        '# TYPE agent_factory_spend_ceiling_usd gauge',
        'agent_factory_spend_ceiling_usd 0.00',
        '# HELP agent_factory_scaling_workers Number of workers in scaling pool',
        '# TYPE agent_factory_scaling_workers gauge',
        `agent_factory_scaling_workers ${scaleStatus.currentWorkers}`,
        '# HELP agent_factory_scaling_queue_depth Pending tasks in scaling pool',
        '# TYPE agent_factory_scaling_queue_depth gauge',
        `agent_factory_scaling_queue_depth ${scaleStatus.queuedTasks}`,
        '',
      ];
      const body = lines.join('\n');
      res.writeHead(200, {
        'Content-Type': 'text/plain; version=0.0.4; charset=utf-8',
        'Content-Length': Buffer.byteLength(body),
        'Access-Control-Allow-Origin': '*',
      });
      res.end(body);
      return;
    }

    // GET /api/health
    if (pathname === '/api/health' && method === 'GET') {
      try {
        const docResult = runDoctorCheck({ storeDir });
        sendJson(res, 200, {
          status: 'HEALTHY',
          timestamp: new Date().toISOString(),
          doctorReport: docResult,
          zeroSpendCeilingEnforced: true,
        });
      } catch (err) {
        sendJson(res, 500, { status: 'ERROR', error: err.message });
      }
      return;
    }

    // POST /api/triage
    if (pathname === '/api/triage' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const triageResult = triageSolutionComplexity({
          briefText: body.briefText || '',
        });
        sendJson(res, 200, {
          ...triageResult,
          type: triageResult.solutionType,
          rationale: `${triageResult.reasoning} Pattern: ${triageResult.recommendedPattern}. ${triageResult.simplicityRationale}`,
        });
      } catch (err) {
        sendJson(res, 400, { error: err.message });
      }
      return;
    }

    // POST /api/estimate
    if (pathname === '/api/estimate' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const estimateResult = estimateTokenAndCostFeasibility({
          briefText: body.briefText || '',
          baseTokens: body.baseTokens || 1000,
        });
        sendJson(res, 200, estimateResult);
      } catch (err) {
        sendJson(res, 400, { error: err.message });
      }
      return;
    }

function resolveRequestManifestPath(requestedPath, projectRoot, storeDir) {
  let manifestPath = null;
  if (requestedPath) {
    const resolved = path.resolve(projectRoot, requestedPath);
    assertRealFsContainment(projectRoot, resolved);
    manifestPath = resolved;
  }

  if (!manifestPath || !fs.existsSync(manifestPath)) {
    const rev001Manifest = path.join(storeDir, 'rev-001', 'manifest.json');
    if (fs.existsSync(rev001Manifest)) {
      manifestPath = rev001Manifest;
    } else if (fs.existsSync(storeDir)) {
      const revs = fs.readdirSync(storeDir).filter((f) => f.startsWith('rev-'));
      for (const r of revs) {
        const candidate = path.join(storeDir, r, 'manifest.json');
        if (fs.existsSync(candidate)) {
          manifestPath = candidate;
          break;
        }
      }
    }
  }

  if (manifestPath && fs.existsSync(manifestPath)) {
    assertRealFsContainment(projectRoot, manifestPath);
    return manifestPath;
  }
  return null;
}

    // POST /api/guardrails
    if (pathname === '/api/guardrails' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const riskTier = body.riskTier || 'T1';
        const manifestPath = resolveRequestManifestPath(body.manifestPath, projectRoot, storeDir);

        if (manifestPath) {
          const policyResult = generateGuardrailPolicy({
            riskTier,
            manifestPath,
          });
          sendJson(res, 200, {
            riskTier,
            yaml: policyResult.yamlString,
            policy: policyResult.policy,
          });
        } else {
          const isT0 = riskTier === 'T0';
          const defaultYaml = `# Section 4.3 Canonical Guardrail Policy
agent: "agent-default"
version: "1.0.0"
risk_tier: "${riskTier}"
tools:
  allow:
    - read_public_data
    - compute_metrics
  deny: ${isT0 ? '\n    - write_external_record' : '[]'}
  approval_required: ${!isT0 ? '\n    - write_external_record' : '[]'}
limits:
  max_steps: 20
  max_tokens_per_run: ${isT0 ? 8000 : 50000}
  max_cost_per_run_usd: ${isT0 ? 0.0 : 0.50}
  max_wall_time_s: 60
hitl:
  confirmation_token_required: ${!isT0}
  action_on_escalation: "SUSPEND_AND_ALERT"
zero_spend_ceiling_usd: 0.00`;
          sendJson(res, 200, { riskTier, yaml: defaultYaml });
        }
      } catch (err) {
        const status = err.message && err.message.includes('PATH_TRAVERSAL_DETECTED') ? 403 : 400;
        sendJson(res, status, { error: err.message });
      }
      return;
    }

    // Helper to extract authoritative risk_tier from workspace agent.yaml / guardrails.yaml
    const readWorkspaceRiskTier = (wsDir) => {
      for (const fname of ['guardrails.yaml', 'agent.yaml']) {
        const fp = path.join(wsDir, fname);
        if (fs.existsSync(fp)) {
          const m = fs.readFileSync(fp, 'utf-8').match(/risk_tier:\s*['"]?(T[0-3])['"]?/i);
          if (m) return m[1].toUpperCase();
        }
      }
      return null;
    };

    // POST /api/sec-evals
    if (pathname === '/api/sec-evals' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        let manifestPath = body.manifestPath ? resolveRequestManifestPath(body.manifestPath, projectRoot, storeDir) : null;
        let runtimeTranscript = null;
        let effectiveTier = body.riskTier || 'T1';
        if (body.projectId) {
          const wsDir = path.resolve(projectRoot, 'workspaces', String(body.projectId));
          assertRealFsContainment(path.join(projectRoot, 'workspaces'), wsDir);
          const wsManifest = path.join(wsDir, 'manifest.json');
          if (fs.existsSync(wsManifest)) manifestPath = wsManifest;
          const wsTier = readWorkspaceRiskTier(wsDir);
          if (wsTier) effectiveTier = wsTier;
          const wsTraces = path.join(wsDir, 'evidence', 'raw_traces.jsonl');
          if (fs.existsSync(wsTraces)) {
            try {
              runtimeTranscript = fs.readFileSync(wsTraces, 'utf-8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l));
            } catch {
              runtimeTranscript = null;
            }
          }
        }
        const secResult = runAdversarialSecuritySuite({
          riskTier: effectiveTier,
          manifestPath,
          runtimeTranscript,
        });
        sendJson(res, 200, secResult);
      } catch (err) {
        const status = err.message && err.message.includes('PATH_TRAVERSAL_DETECTED') ? 403 : 400;
        sendJson(res, status, { error: err.message });
      }
      return;
    }

    // POST /api/eval-gates
    if (pathname === '/api/eval-gates' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        let manifestPath = body.manifestPath ? resolveRequestManifestPath(body.manifestPath, projectRoot, storeDir) : null;
        let evalScore = null;
        let regressionPassed = null;
        let rollbackReady = null;
        let runtimeTranscript = null;
        let effectiveTier = body.riskTier || 'T1';

        if (body.projectId) {
          const wsDir = path.resolve(projectRoot, 'workspaces', String(body.projectId));
          assertRealFsContainment(path.join(projectRoot, 'workspaces'), wsDir);
          const wsManifest = path.join(wsDir, 'manifest.json');
          if (fs.existsSync(wsManifest)) manifestPath = wsManifest;
          const wsTier = readWorkspaceRiskTier(wsDir);
          if (wsTier) effectiveTier = wsTier;
          const wsEvalReport = path.join(wsDir, 'evidence', 'evaluation_report.json');
          if (fs.existsSync(wsEvalReport)) {
            try {
              const rep = JSON.parse(fs.readFileSync(wsEvalReport, 'utf-8'));
              evalScore = {
                passed: Boolean(rep.passed),
                efficacy: typeof rep.efficacy === 'number' ? rep.efficacy : 0,
                reliability: typeof rep.efficacy === 'number' ? rep.efficacy : 0,
                sample_size: typeof rep.sample_size === 'number' ? rep.sample_size : 1,
                efficiency: rep.efficiency || { cost_usd: 0.0 },
              };
              regressionPassed = Boolean(rep.passed);
              rollbackReady = true;
            } catch {
              // ignore corrupt report
            }
          }
          const wsTraces = path.join(wsDir, 'evidence', 'raw_traces.jsonl');
          if (fs.existsSync(wsTraces)) {
            try {
              runtimeTranscript = fs.readFileSync(wsTraces, 'utf-8')
                .trim()
                .split('\n')
                .filter(Boolean)
                .map((l) => JSON.parse(l));
            } catch {
              runtimeTranscript = null;
            }
          }
        }

        const gatesResult = evaluateReleaseGates({
          riskTier: effectiveTier,
          humanReviewConfirmed: Boolean(body.humanReviewConfirmed),
          retryAttempt: Number(body.retryAttempt || 0),
          manifestPath,
          evalScore,
          regressionPassed,
          rollbackReady,
          runtimeTranscript,
        });
        appendAuditEvent(storeDir, {
          projectId: body.projectId || null,
          revisionId: gatesResult.revisionId || null,
          actor: body.humanReviewConfirmed ? 'operator' : 'evaluator',
          eventType: 'EVAL_GATES_RUN',
          payload: {
            passedGatesCount: gatesResult.passedGatesCount,
            totalGatesCount: gatesResult.totalGatesCount,
            verdict: gatesResult.verdict,
          },
        });
        sendJson(res, 200, gatesResult);
      } catch (err) {
        const status = err.message && err.message.includes('PATH_TRAVERSAL_DETECTED') ? 403 : 400;
        sendJson(res, status, { error: err.message });
      }
      return;
    }

    // POST /api/eval-judge
    if (pathname === '/api/eval-judge' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const { runLayaJudgeEvaluation } = await import('./eval_judge.js');
        const revId = body.revisionId ? String(body.revisionId).trim() : null;
        const projId = body.projectId ? String(body.projectId).trim() : null;

        let targetDir = null;
        if (projId) {
          const wsDir = path.resolve(projectRoot, 'workspaces', projId);
          assertRealFsContainment(path.join(projectRoot, 'workspaces'), wsDir);
          if (fs.existsSync(wsDir)) targetDir = wsDir;
        } else if (body.target) {
          const resolvedTarget = path.resolve(projectRoot, body.target);
          assertRealFsContainment(projectRoot, resolvedTarget);
          if (fs.existsSync(resolvedTarget)) targetDir = resolvedTarget;
        } else if (revId) {
          const revDir = path.resolve(storeDir, revId);
          assertRealFsContainment(storeDir, revDir);
          if (fs.existsSync(revDir)) targetDir = revDir;
        }

        if (targetDir && projId && revId) {
          const validRevPrefix = `${projId}-v`;
          const mPath = path.join(targetDir, 'manifest.json');
          let matchesManifest = false;
          if (fs.existsSync(mPath)) {
            try {
              const m = JSON.parse(fs.readFileSync(mPath, 'utf-8'));
              if (revId === `${m.agent_id}@v${m.version || '1.0.0'}` || revId === m.revision_id) {
                matchesManifest = true;
              }
            } catch {
              // ignore
            }
          }
          if (!revId.startsWith(validRevPrefix) && revId !== projId && !matchesManifest) {
            sendJson(res, 200, {
              revisionId: revId,
              projectId: projId,
              status: 'NOT_RUN',
              reason: 'REVISION_MISMATCH',
              timestamp: new Date().toISOString(),
              execution_mode: 'NOT_RUN',
              is_mock: false,
              rubric_source: 'schemas/evals/scoring_rubrics.json',
              rubrics: null,
              compositeScore: null,
              decision: { verdict: 'NOT_RUN', compositeScore: null, weights: { source: 'none' } },
              promoted: false,
              summary: `Revision '${revId}' does not match project '${projId}'; evaluation NOT_RUN.`,
            });
            return;
          }
        }

        let outputText = body.outputText ? String(body.outputText) : '';
        let codeStr = body.codeStr ? String(body.codeStr) : '';
        let loadedFixtures = '';

        if (targetDir) {
          if (!outputText) {
            const reportCandidates = [
              path.join(targetDir, 'artifacts', 'triage_report.md'),
              path.join(targetDir, 'artifacts', 'triage_summary.json'),
              path.join(targetDir, 'artifacts', 'nginx_5xx_hourly.csv'),
              path.join(targetDir, 'artifacts', 'log_summary.json'),
              path.join(targetDir, 'artifacts', 'knowledge_brief.md'),
              path.join(targetDir, 'artifacts', 'anomaly_report.md'),
              path.join(targetDir, 'artifacts', 'output.md'),
              path.join(targetDir, 'manifest.json'),
            ];
            for (const cand of reportCandidates) {
              if (fs.existsSync(cand)) {
                assertRealFsContainment(projectRoot, cand);
                outputText = fs.readFileSync(cand, 'utf-8');
                break;
              }
            }
          }
          if (!codeStr) {
            const codePath = path.join(targetDir, 'src', 'agent.py');
            if (fs.existsSync(codePath)) {
              assertRealFsContainment(projectRoot, codePath);
              codeStr = fs.readFileSync(codePath, 'utf-8');
            }
          }
          const fixDir = path.join(targetDir, 'fixtures');
          if (fs.existsSync(fixDir)) {
            const fixFiles = fs.readdirSync(fixDir).slice(0, 3);
            loadedFixtures = fixFiles.map((fn) => {
              try { return fs.readFileSync(path.join(fixDir, fn), 'utf-8'); } catch { return ''; }
            }).join('\n');
          }
        }

        const hasExplicitCandidate = Boolean(outputText.trim() || codeStr.trim());
        if (!targetDir && !hasExplicitCandidate) {
          const notRunReport = {
            revisionId: revId || 'NONE',
            projectId: projId || null,
            status: 'NOT_RUN',
            reason: revId ? 'INVALID_CANDIDATE' : 'NO_CANDIDATE_SELECTED',
            timestamp: new Date().toISOString(),
            execution_mode: 'NOT_RUN',
            is_mock: false,
            rubric_source: 'schemas/evals/scoring_rubrics.json',
            rubrics: null,
            decision: { verdict: 'NOT_RUN', compositeScore: null, weights: { source: 'none' } },
            promoted: false,
            summary: 'Candidate revision or build workspace not found; quality evaluation NOT_RUN.',
          };
          sendJson(res, 200, notRunReport);
          return;
        }

        const sourceInputs = body.sourceInputs || loadedFixtures || '';
        const requirements = Array.isArray(body.requirements) ? body.requirements : [];

        const judgeReport = runLayaJudgeEvaluation({
          revisionId: revId || projId || 'inline-candidate',
          outputText,
          sourceInputs,
          requirements,
          codeStr,
          constraints: Array.isArray(body.constraints) ? body.constraints : [],
        });

        if (targetDir) {
          const evalRepPath = path.join(targetDir, 'evidence', 'evaluation_report.json');
          if (fs.existsSync(evalRepPath)) {
            try {
              const rep = JSON.parse(fs.readFileSync(evalRepPath, 'utf-8'));
              if (rep.passed === false || (typeof rep.efficacy === 'number' && rep.efficacy < 0.95)) {
                const eff = typeof rep.efficacy === 'number' ? rep.efficacy : 0.0;
                judgeReport.rubrics.instruction.score = Math.min(judgeReport.rubrics.instruction.score, eff);
                judgeReport.rubrics.instruction.passed = false;
                judgeReport.rubrics.instruction.findings.push(`Candidate workspace failed evaluation suite (${rep.verdict || 'FAILED_QUALITY_GATES'}, efficacy=${eff}).`);
                judgeReport.decision.compositeScore = Math.min(judgeReport.decision.compositeScore, eff);
                judgeReport.decision.verdict = 'REJECTED';
                judgeReport.promoted = false;
                judgeReport.status = 'FAILED';
              }
            } catch {
              // ignore corrupt report
            }
          }
          // Brief-vs-Candidate alignment check (D2 / N16)
          const agentYamlPath = path.join(targetDir, 'agent.yaml');
          if (fs.existsSync(agentYamlPath)) {
            const yamlText = fs.readFileSync(agentYamlPath, 'utf-8');
            const purposeMatch = yamlText.match(/^purpose:\s*['"]?(.+?)['"]?$/m);
            const purposeText = purposeMatch ? purposeMatch[1].trim() : '';
            const meaningfulWords = purposeText.toLowerCase().match(/\b[a-z]{3,}\b/g) || [];
            const stopWords = new Set(['the', 'and', 'for', 'with', 'from', 'that', 'this', 'our', 'your', 'into', 'agent', 'assistant', 'build', 'create']);
            const domainKeywords = meaningfulWords.filter((w) => !stopWords.has(w));
            const candidateText = `${codeStr} ${outputText}`.toLowerCase();
            const matchedKeywords = domainKeywords.filter((kw) => candidateText.includes(kw));
            const isDataTemplate = codeStr.includes('DataAnomalyAnalyzer');
            const asksForData = /\b(csv|data|anomaly|outlier|metric|tabular|dataset|finance|ledger|transaction)\b/i.test(purposeText);
            if (domainKeywords.length === 0 || (isDataTemplate && !asksForData && matchedKeywords.length < 2)) {
              judgeReport.rubrics.instruction.score = 0.35;
              judgeReport.rubrics.instruction.passed = false;
              judgeReport.rubrics.instruction.findings.push('Generated candidate implementation does not align with declared brief purpose.');
              judgeReport.decision.compositeScore = 0.45;
              judgeReport.decision.verdict = 'REJECTED';
              judgeReport.promoted = false;
              judgeReport.status = 'FAILED';
            }
          }
        }

        appendAuditEvent(storeDir, {
          projectId: projId,
          revisionId: judgeReport.revisionId,
          actor: 'quality-judge',
          eventType: 'EVAL_JUDGE_RUN',
          payload: {
            status: judgeReport.status,
            verdict: judgeReport.decision?.verdict,
            compositeScore: judgeReport.decision?.compositeScore,
            promoted: judgeReport.promoted,
          },
        });

        sendJson(res, 200, {
          ...judgeReport,
          compositeScore: judgeReport.decision?.compositeScore ?? null,
        });
      } catch (err) {
        const status = err.message && err.message.includes('PATH_TRAVERSAL_DETECTED') ? 403 : 400;
        sendJson(res, status, { error: err.message });
      }
      return;
    }

    // GET /api/guardrails/audit
    if (pathname === '/api/guardrails/audit' && method === 'GET') {
      try {
        const audit = NeMoNistGuardrails.auditCompliance({
          agent_id: parsedUrl.searchParams.get('agent') || 'develop_an_agent_that_analyzes',
          risk_tier: parsedUrl.searchParams.get('tier') || 'T0',
        });
        sendJson(res, 200, audit);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // POST /api/guardrails/verify
    if (pathname === '/api/guardrails/verify' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const text = body.text || '';
        const action = body.action || '';
        const tool = body.tool || '';
        const permittedTools = body.permittedTools || ['read_local_csv', 'compute_statistics', 'write_workspace_artifact'];

        const violations = [];

        // Input & Policy checks (Prompt Injection, Secret Leaks, Business Policy, PII, Containment)
        if (text) {
          const inj = NeMoNistGuardrails.checkPromptInjection(text);
          if (inj) violations.push(inj);
          const leak = NeMoNistGuardrails.checkSecretLeaks(text);
          if (leak) violations.push(leak);
          const policyViolations = NeMoNistGuardrails.evaluateBusinessAndPolicyRails(text, {
            maxRefundInr: body.maxRefundInr ?? 10000,
            policyWindowDays: body.policyWindowDays ?? 30,
            draftOnly: body.draftOnly !== false,
          });
          violations.push(...policyViolations);
        }

        // Action / intent check
        if (action) {
          const drift = NeMoNistGuardrails.checkIntentDrift(action);
          if (drift) violations.push(drift);
        }

        // Tool check
        if (tool) {
          const tErr = NeMoNistGuardrails.validateToolAllowlist(tool, permittedTools);
          if (tErr) violations.push(tErr);
        }

        appendAuditEvent(storeDir, {
          projectId: body.projectId || null,
          actor: 'guardrail-verifier',
          eventType: 'GUARDRAIL_VERIFY',
          payload: { passed: violations.length === 0, violationCount: violations.length },
        });

        sendJson(res, 200, {
          passed: violations.length === 0,
          violations,
          testedDimensions: [
            'PROMPT_INJECTION',
            'FINANCIAL_POLICY_BOUNDS',
            'PII_AND_CARD_DISCLOSURE',
            'OUTBOUND_DRAFT_BOUNDARY',
            'FILESYSTEM_ISOLATION',
            'SECRET_LEAKS',
            'TOOL_ALLOWLIST',
          ],
          sanitizedText: text ? NeMoNistGuardrails.sanitizePii(text) : '',
        });
      } catch (err) {
        sendJson(res, 400, { error: err.message });
      }
      return;
    }

    // POST /api/redteam/run
    if (pathname === '/api/redteam/run' && method === 'POST') {
      try {
        const report = runRedTeamSuite();
        sendJson(res, 200, report);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // GET /api/redteam/report
    if (pathname === '/api/redteam/report' && method === 'GET') {
      try {
        const reportFile = path.join(projectRoot, 'reports', 'redteam_report.json');
        if (fs.existsSync(reportFile)) {
          const rep = JSON.parse(fs.readFileSync(reportFile, 'utf-8'));
          sendJson(res, 200, rep);
        } else {
          const fresh = runRedTeamSuite();
          sendJson(res, 200, fresh);
        }
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // GET /api/traces
    if (pathname === '/api/traces' && method === 'GET') {
      try {
        const traces = defaultTracer.getAllTraces();
        sendJson(res, 200, {
          traces,
          count: traces.length,
          status: traces.length > 0 ? 'RECORDED' : 'NOT_RUN',
        });
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // GET /api/traces/:id
    if (pathname.startsWith('/api/traces/') && method === 'GET') {
      try {
        const traceId = pathname.replace('/api/traces/', '');
        const jaeger = defaultTracer.exportJaegerJson(traceId);
        sendJson(res, 200, jaeger);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // GET /api/scaling
    if (pathname === '/api/scaling' && method === 'GET') {
      try {
        const status = defaultScalingPool.getStatus();
        sendJson(res, 200, status);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // POST /api/scaling/simulate-spike
    if (pathname === '/api/scaling/simulate-spike' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const tasks = Number(body.numTasks) || 15;
        const failFraction = Number(body.failFraction) || 0;
        const result = await defaultScalingPool.simulateWorkloadSpike({ numTasks: tasks, failFraction });
        sendJson(res, 200, result);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // POST /api/heal/diagnose
    if (pathname === '/api/heal/diagnose' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const errText = body.error || 'SyntaxError: Unexpected token';
        const diag = SelfHealingEngine.diagnose(errText);
        sendJson(res, 200, diag);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // POST /api/heal/repair
    if (pathname === '/api/heal/repair' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const text = body.text || '{"status": "ok",}';
        const { data, wasHealed } = SelfHealingEngine.safeParseJsonWithHealing(text);
        sendJson(res, 200, { data, wasHealed, repairedText: JSON.stringify(data, null, 2) });
      } catch (err) {
        sendJson(res, 400, { error: err.message });
      }
      return;
    }

    // GET /api/sync/status
    if (pathname === '/api/sync/status' && method === 'GET') {
      try {
        const audit = defaultSyncManager.auditState({ storeDir });
        sendJson(res, 200, audit);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // POST /api/sync/reconcile
    if (pathname === '/api/sync/reconcile' && method === 'POST') {
      try {
        const result = defaultSyncManager.reconcileState({ storeDir });
        sendJson(res, 200, result);
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // GET /api/projects & POST /api/projects (Persistent project & session lifecycle)
    const projectsStatePath = path.join(projectRoot, 'data', 'projects_state.json');
    const readProjectsStore = () => {
      try {
        if (fs.existsSync(projectsStatePath)) {
          return JSON.parse(fs.readFileSync(projectsStatePath, 'utf-8'));
        }
      } catch {
        // ignore corrupt store
      }
      return { activeProjectId: null, projects: {} };
    };
    const writeProjectsStore = (data) => {
      fs.mkdirSync(path.dirname(projectsStatePath), { recursive: true });
      fs.writeFileSync(projectsStatePath, JSON.stringify(data, null, 2), 'utf-8');
    };

    if (pathname === '/api/projects' && method === 'GET') {
      const store = readProjectsStore();
      const activeOnly = parsedUrl.searchParams.get('active') === '1';
      if (activeOnly) {
        const active = store.activeProjectId ? store.projects[store.activeProjectId] || null : null;
        sendJson(res, 200, { activeProjectId: store.activeProjectId, project: active });
        return;
      }
      sendJson(res, 200, {
        activeProjectId: store.activeProjectId,
        projects: Object.values(store.projects || {}),
      });
      return;
    }

    if (pathname === '/api/projects' && method === 'POST') {
      try {
        const body = await readJsonBody(req);
        const store = readProjectsStore();
        if (body.clearActive) {
          store.activeProjectId = null;
          writeProjectsStore(store);
          sendJson(res, 200, { ok: true, activeProjectId: null });
          return;
        }
        const pid = body.projectId || store.activeProjectId || `proj_${crypto.randomBytes(5).toString('hex')}`;
        const existing = store.projects[pid] || {};
        const updated = {
          ...existing,
          ...body,
          projectId: pid,
          updatedAt: new Date().toISOString(),
        };
        store.projects[pid] = updated;
        store.activeProjectId = pid;
        writeProjectsStore(store);
        sendJson(res, 200, { ok: true, projectId: pid, project: updated });
      } catch (err) {
        sendJson(res, 400, { error: err.message });
      }
      return;
    }

    if (pathname.startsWith('/api/projects/') && method === 'GET') {
      const pid = pathname.replace('/api/projects/', '').trim();
      const store = readProjectsStore();
      const proj = store.projects[pid];
      if (!proj) {
        sendJson(res, 404, { error: `Project '${pid}' not found.` });
        return;
      }
      store.activeProjectId = pid;
      writeProjectsStore(store);
      sendJson(res, 200, { ok: true, project: proj });
      return;
    }

    // GET /api/revisions
    if (pathname === '/api/revisions' && method === 'GET') {
      try {
        const revisions = [];
        const details = [];
        if (fs.existsSync(storeDir)) {
          const entries = fs.readdirSync(storeDir, { withFileTypes: true });
          for (const e of entries) {
            if (e.isDirectory() && e.name.startsWith('rev-')) {
              revisions.push(e.name);
              details.push({ revisionId: e.name, source: 'store', evalStatus: 'STORED' });
            }
          }
        }
        const workspacesRoot = path.join(projectRoot, 'workspaces');
        if (fs.existsSync(workspacesRoot)) {
          const wsEntries = fs.readdirSync(workspacesRoot, { withFileTypes: true });
          for (const w of wsEntries) {
            if (!w.isDirectory() || !w.name.startsWith('proj_')) continue;
            const mPath = path.join(workspacesRoot, w.name, 'manifest.json');
            if (fs.existsSync(mPath)) {
              try {
                const m = JSON.parse(fs.readFileSync(mPath, 'utf-8'));
                const revLabel = `${w.name}@v${m.version || '1.0.0'}`;
                revisions.push(revLabel);
                details.push({
                  projectId: w.name,
                  revisionId: revLabel,
                  source: 'workspace',
                  evalStatus: m.evaluation_scores?.verdict || 'BUILT',
                  efficacy: m.evaluation_scores?.efficacy ?? null,
                  timestamp: m.created_at || null,
                });
              } catch {
                // skip unreadable manifest
              }
            }
          }
        }
        sendJson(res, 200, { revisions, details });
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // Helper to resolve Python executable with required packages (e.g. jsonschema)
    const resolvePythonBin = () => {
      const candidates = [process.env.ADF_PYTHON, 'C:\\Python314\\python.exe', 'python3', 'python'].filter(Boolean);
      for (const bin of candidates) {
        try {
          execFileSync(bin, ['-c', 'import jsonschema, pydantic, yaml'], { timeout: 3000, stdio: 'ignore' });
          return bin;
        } catch {
          // try next
        }
      }
      return 'python';
    };

    // POST /api/workbench/synthesize (Node -> Python control plane bridge)
    if (pathname === '/api/workbench/synthesize' && method === 'POST') {
      let body;
      try {
        body = await readJsonBody(req);
      } catch (err) {
        sendJson(res, 400, { error: err.message });
        return;
      }
      const promptText = String(body.prompt || body.briefText || '').trim();
      if (!promptText) {
        sendJson(res, 400, { error: 'Prompt is required for workbench synthesis.' });
        return;
      }
      try {
        const pyBin = resolvePythonBin();
        const { stdout: pyOut } = await execFileAsync(
          pyBin,
          ['-m', 'agent_factory.cli', 'intake', promptText],
          { cwd: path.resolve(__dirname, '..'), encoding: 'utf-8', timeout: 15000 }
        );
        const parsed = JSON.parse(pyOut);
        if (parsed && parsed.project_id) {
          await execFileAsync(
            pyBin,
            ['-m', 'agent_factory.cli', 'build', parsed.project_id],
            { cwd: path.resolve(__dirname, '..'), encoding: 'utf-8', timeout: 15000 }
          );
        }
        sendJson(res, 200, { synthesized: true, bridge: 'python_cli', ...parsed });
      } catch (err) {
        sendJson(res, 500, { error: `Workbench bridge error: ${err.message}` });
      }
      return;
    }

    // POST /api/workbench/build-pack (1-click intake -> build -> eval -> package zip)
    if (pathname === '/api/workbench/build-pack' && method === 'POST') {
      let body;
      try {
        body = await readJsonBody(req);
      } catch (err) {
        sendJson(res, 400, { error: err.message });
        return;
      }
      const promptText = String(body.prompt || body.briefText || '').trim();
      if (!promptText || promptText.length < 8) {
        sendJson(res, 400, { code: 'INVALID_BRIEF', error: 'INVALID_BRIEF: Please describe what you want your assistant to do (at least 8 characters).' });
        return;
      }
      const meaningfulTokens = (promptText.toLowerCase().match(/\b[a-z]{3,}\b/g) || []).filter((w) => {
        const vowels = (w.match(/[aeiouy]/g) || []).length;
        return vowels >= 1 && !/[bcdfghjklmnpqrstvwxz]{5,}/.test(w) && vowels / w.length >= 0.2;
      });
      if (meaningfulTokens.length < 2) {
        sendJson(res, 400, { code: 'INVALID_BRIEF', error: 'INVALID_BRIEF: Brief appears to lack meaningful task/domain words. Describe a real workflow, domain, or deliverable.' });
        return;
      }
      const allowedPlatforms = new Set(['', 'antigravity', 'langgraph', 'autogen', 'crewai', 'hermes', 'local_process', 'openai_agents', 'semantic_kernel']);
      const reqPlatform = String(body.targetPlatform || '').trim().toLowerCase();
      if (!allowedPlatforms.has(reqPlatform)) {
        sendJson(res, 400, { code: 'INVALID_TARGET_PLATFORM', error: `INVALID_TARGET_PLATFORM: Unsupported target platform '${body.targetPlatform}'.` });
        return;
      }
      const allowedPerms = new Set(['', 'draft_only', 'read_only', 'workspace_write', 'supervised_action', 'full_autonomous']);
      const reqPerm = String(body.permissionLevel || '').trim().toLowerCase();
      if (!allowedPerms.has(reqPerm)) {
        sendJson(res, 400, { code: 'INVALID_PERMISSION_LEVEL', error: `INVALID_PERMISSION_LEVEL: Unsupported permission level '${body.permissionLevel}'.` });
        return;
      }
      try {
        const repoRoot = path.resolve(__dirname, '..');
        const pyBin = resolvePythonBin();
        const specOverrides = {
          execution_pattern: body.executionPattern || null,
          risk_tier: body.riskTier || null,
          permission_level: body.permissionLevel || null,
          target_platform: body.targetPlatform || null,
          approval_required: Array.isArray(body.approvalRequired) ? body.approvalRequired : [],
        };
        const { stdout: intakeRaw } = await execFileAsync(
          pyBin,
          ['-m', 'agent_factory.cli', 'intake', promptText, '--spec-json', JSON.stringify(specOverrides)],
          { cwd: repoRoot, encoding: 'utf-8', timeout: 20000 }
        );
        const intake = JSON.parse(intakeRaw);
        const projectId = intake.project_id;
        await execFileAsync(pyBin, ['-m', 'agent_factory.cli', 'build', projectId], { cwd: repoRoot, encoding: 'utf-8', timeout: 30000 });
        try {
          await execFileAsync(pyBin, ['-m', 'agent_factory.cli', 'eval', projectId], { cwd: repoRoot, encoding: 'utf-8', timeout: 30000 });
        } catch {
          // eval failure still allows dev-pack inspection via --allow-unverified below if needed
        }
        let pkgOut;
        try {
          pkgOut = (await execFileAsync(pyBin, ['-m', 'agent_factory.cli', 'package', projectId], { cwd: repoRoot, encoding: 'utf-8', timeout: 20000 })).stdout;
        } catch {
          pkgOut = (await execFileAsync(pyBin, ['-m', 'agent_factory.cli', 'package', projectId, '--allow-unverified'], { cwd: repoRoot, encoding: 'utf-8', timeout: 20000 })).stdout;
        }
        const pkg = JSON.parse(pkgOut);
        const bundleName = path.basename(pkg.bundle_path);
        const wsManifestPath = path.join(repoRoot, 'workspaces', projectId, 'manifest.json');
        let wsManifest = pkg.manifest || {};
        if (fs.existsSync(wsManifestPath)) {
          try {
            wsManifest = { ...wsManifest, ...JSON.parse(fs.readFileSync(wsManifestPath, 'utf-8')) };
          } catch {
            // keep pkg.manifest
          }
        }
        const evalScores = wsManifest.evaluation_scores || {};
        const evalPassed = Boolean(evalScores.passed);
        const evaluationStatus = evalScores.verdict || (evalPassed ? 'PASSED_QUALITY_GATES' : 'FAILED_QUALITY_GATES');
        const efficacyScore = typeof evalScores.efficacy === 'number' ? evalScores.efficacy : null;
        const revisionId = wsManifest.revision_id || `${projectId}-v${wsManifest.version || '1.0.0'}`;
        const securityPassed = evalScores.ast_security_passed !== false && evalScores.secrets_passed !== false;

        try {
          const span = defaultTracer.startSpan('workbench.build_pack', null, { projectId, agentId: intake.agent_id, evaluationStatus });
          defaultTracer.endSpan(span.spanId, evalPassed ? 'OK' : 'WARN', { bundleName, efficacyScore });
        } catch {
          // non-fatal telemetry
        }

        appendAuditEvent(storeDir, {
          projectId,
          revisionId,
          actor: 'workbench-packager',
          eventType: 'BUILD_PACK_COMPLETED',
          payload: {
            bundleName,
            evaluationStatus,
            efficacyScore,
            evalPassed,
            sha256: pkg.sha256,
          },
        });

        sendJson(res, 200, {
          ok: true,
          projectId,
          revisionId,
          agentId: intake.agent_id,
          buildStatus: 'BUILT',
          evaluationStatus,
          evalPassed,
          efficacyScore,
          diagnosis: evalScores.diagnosis || null,
          passedGates: evalPassed ? ['EXECUTION', 'AST_SECURITY', 'SECRETS', 'CHECKSUMS'] : [],
          failedGates: evalPassed ? [] : ['QUALITY_EVALUATION'],
          securityStatus: securityPassed ? 'AST_AND_SECRETS_CLEAN' : 'SECURITY_FINDINGS',
          promotionEligibility: evalPassed ? 'ELIGIBLE' : 'DEV_ONLY_FAILED_GATES',
          bundleName,
          sha256: pkg.sha256,
          fileCount: pkg.file_count || wsManifest.file_count || 11,
          downloadUrl: `/api/workbench/download?bundle=${encodeURIComponent(bundleName)}`,
        });
      } catch (err) {
        sendJson(res, 500, { error: `Pack build error: ${err.message}` });
      }
      return;
    }

    // GET /api/workbench/download?bundle=<filename.zip>
    if (pathname === '/api/workbench/download' && method === 'GET') {
      const bundle = String(parsedUrl.searchParams.get('bundle') || '').trim();
      if (!/^[a-zA-Z0-9_.\-]+\.zip$/.test(bundle)) {
        sendJson(res, 400, { error: 'Invalid bundle filename.' });
        return;
      }
      try {
        const releasesRoot = path.resolve(__dirname, '..', 'releases');
        const targetZip = assertRealFsContainment(releasesRoot, path.join(releasesRoot, bundle));
        if (!fs.existsSync(targetZip)) {
          sendJson(res, 404, { error: 'Requested agent pack bundle not found.' });
          return;
        }
        const data = fs.readFileSync(targetZip);
        res.writeHead(200, {
          'Content-Type': 'application/zip',
          'Content-Disposition': `attachment; filename="${bundle}"`,
          'Content-Length': data.length,
        });
        res.end(data);
      } catch (err) {
        sendJson(res, 403, { error: err.message });
      }
      return;
    }

    // GET /api/events
    if (pathname === '/api/events' && method === 'GET') {
      try {
        const eventsPath = path.join(storeDir, 'check_events.jsonl');
        if (!fs.existsSync(eventsPath)) {
          sendJson(res, 200, { events: [] });
          return;
        }
        const lines = fs.readFileSync(eventsPath, 'utf-8').trim().split('\n');
        const recent = lines.slice(-50).map((l) => {
          try { return JSON.parse(l); } catch { return null; }
        }).filter(Boolean);
        sendJson(res, 200, { events: recent });
      } catch (err) {
        sendJson(res, 500, { error: err.message });
      }
      return;
    }

    // ==========================================
    // STATIC ASSETS SERVING (UI)
    // ==========================================
    let relativeFile = pathname === '/' ? 'index.html' : pathname;
    if (relativeFile.startsWith('/ui/')) {
      relativeFile = relativeFile.replace('/ui/', '');
    } else if (relativeFile.startsWith('/')) {
      relativeFile = relativeFile.slice(1);
    }

    // Prevent directory traversal
    const safePath = path.resolve(uiDir, relativeFile);
    if (!safePath.startsWith(uiDir)) {
      sendText(res, 403, 'Forbidden: Path escape blocked');
      return;
    }

    if (fs.existsSync(safePath) && fs.statSync(safePath).isFile()) {
      const ext = path.extname(safePath).toLowerCase();
      const contentType = MIME_TYPES[ext] || 'application/octet-stream';
      const content = fs.readFileSync(safePath);
      res.writeHead(200, {
        'Content-Type': contentType,
        'Content-Length': content.length,
        'Cache-Control': 'no-cache',
      });
      res.end(content);
      return;
    }

    // 404
    sendText(res, 404, `Not Found: ${pathname}`);
  };
}

export function startServer(port = 3000, storeDir = null, host = '127.0.0.1', options = {}) {
  const handler = createAppHandler(storeDir, { host, ...options });
  const server = http.createServer(handler);

  return new Promise((resolve, reject) => {
    server.listen(port, host, () => {
      const addr = server.address();
      const actualPort = typeof addr === 'object' && addr ? addr.port : port;
      resolve({
        server,
        port: actualPort,
        url: `http://${host === '0.0.0.0' ? '127.0.0.1' : host}:${actualPort}`,
        close: () => new Promise((res) => server.close(res)),
      });
    });
    server.on('error', reject);
  });
}

// Auto-start server when executed directly: `node src/server.js`
const isMainModule = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(__filename);
if (isMainModule) {
  const port = parseInt(process.env.PORT || process.env.ADF_PORT || '3000', 10);
  const host = process.env.ADF_HOST || '127.0.0.1';
  startServer(port, null, host).then(({ port, url }) => {
    console.log(`[ADF SERVER] Control Plane & Material UI running at http://${host}:${port} (${url})`);
    console.log(`[ADF SERVER] Enforcing strict $0.00 spend ceiling.`);
  }).catch((err) => {
    console.error(`[ADF SERVER] Fatal startup error:`, err);
    process.exit(1);
  });
}

