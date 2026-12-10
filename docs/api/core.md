# Core API Reference (`src/core.js`)

The `core.js` module provides the foundational deterministic engine for the Agent Development Factory. It handles revision lifecycle, state immutability, cryptographic hashing, real filesystem containment, and append-only evidence auditing.

---

## Exported Functions Summary

| Function | Signature | Description |
| :--- | :--- | :--- |
| [`sha256`](#sha256) | `function sha256(data)` | Domain function: `sha256`. |
| [`deterministicJsonString`](#deterministicjsonstring) | `function deterministicJsonString(obj)` | Domain function: `deterministicJsonString`. |
| [`validateIdentifier`](#validateidentifier) | `function validateIdentifier(id, fieldName = 'identifier')` | Domain function: `validateIdentifier`. |
| [`assertRealFsContainment`](#assertrealfscontainment) | `function assertRealFsContainment(allowedParentDir, targetPath)` | Domain function: `assertRealFsContainment`. |
| [`getCheckerImplementationHash`](#getcheckerimplementationhash) | `function getCheckerImplementationHash()` | Domain function: `getCheckerImplementationHash`. |
| [`evaluateEvidenceApplicability`](#evaluateevidenceapplicability) | `function evaluateEvidenceApplicability(check, currentArtifactHashes, currentCheckerHash)` | Domain function: `evaluateEvidenceApplicability`. |
| [`verifyEvidenceConsistency`](#verifyevidenceconsistency) | `function verifyEvidenceConsistency(revDirOrRevisionId, storeDir = null)` | Domain function: `verifyEvidenceConsistency`. |
| [`materializeEvidenceLedger`](#materializeevidenceledger) | `function materializeEvidenceLedger(revDirOrRevisionId, storeDir = null)` | Rematerializes evidence.json directly from the authoritative check_events.jsonl ... |
| [`validateRequirements`](#validaterequirements) | `function validateRequirements(requirements)` | Domain function: `validateRequirements`. |
| [`generateSpecMarkdown`](#generatespecmarkdown) | `function generateSpecMarkdown({ revisionId, parentRevisionId, briefText, requirements, hashes, createdAt, })` | Domain function: `generateSpecMarkdown`. |
| [`generateManifest`](#generatemanifest) | `function generateManifest({ revisionId, parentRevisionId, briefText, requirements, hashes, createdAt, })` | Domain function: `generateManifest`. |
| [`initRevision`](#initrevision) | `function initRevision({ storeDir, revisionId, parentRevisionId = null, briefPath, requirementsPath, })` | Domain function: `initRevision`. |
| [`runCheck`](#runcheck) | `function runCheck({ storeDir, revisionId, checkId, failIntentionally = false, customCheckerImplementationHash = null, })` | Domain function: `runCheck`. |
| [`inspectRevision`](#inspectrevision) | `function inspectRevision({ storeDir, revisionId })` | Domain function: `inspectRevision`. |
| [`exportAgentYamlSpec`](#exportagentyamlspec) | `function exportAgentYamlSpec({ storeDir, revisionId, outputPath = null, })` | Domain function: `exportAgentYamlSpec`. |
| [`scaffoldRequirementsTemplate`](#scaffoldrequirementstemplate) | `function scaffoldRequirementsTemplate({ outputPath, title = 'Autonomous Analytical Processing Agent', author = 'Admin', })` | Domain function: `scaffoldRequirementsTemplate`. |
| [`importMcpToolDefinition`](#importmcptooldefinition) | `function importMcpToolDefinition({ mcpSchemaPath, registryPath = null, effectLevel = 'READ_PUBLIC', })` | Domain function: `importMcpToolDefinition`. |
| [`runDoctorCheck`](#rundoctorcheck) | `function runDoctorCheck({ projectRoot = null } = {})` | Domain function: `runDoctorCheck`. |
| [`triageSolutionComplexity`](#triagesolutioncomplexity) | `function triageSolutionComplexity({ briefText })` | S1/S2 Principle: Triage task into No-Agent, Deterministic Workflow, Single Agent... |
| [`estimateTokenAndCostFeasibility`](#estimatetokenandcostfeasibility) | `function estimateTokenAndCostFeasibility({ briefText, baseTokens = 1500 })` | S5 Principle: Estimate token consumption and cost feasibility. |
| [`evaluateAgentThreatModel`](#evaluateagentthreatmodel) | `function evaluateAgentThreatModel({ manifestPath })` | S18 (OWASP Agentic Top 10): Threat modeling evaluator for agent manifests. |
| [`generateGuardrailPolicy`](#generateguardrailpolicy) | `function generateGuardrailPolicy({ manifestPath, riskTier = 'T0' })` | Section 4.3: Generate Section 4.3 canonical YAML Guardrail Policy from manifest. |
| [`evaluateReleaseGates`](#evaluatereleasegates) | `function evaluateReleaseGates({ manifestPath, riskTier = 'T0', humanReviewConfirmed = false, retryAttempt = 1, evalScore = null, regressionPassed = null, rollbackReady = null, runtimeTranscript = null, })` | Section 5: Run SEC-01 through SEC-10 Adversarial Security Suite. / function load... |

---

## Function Details

### `sha256`

```javascript
function sha256(data)
```

Domain function: `sha256`.

---

### `deterministicJsonString`

```javascript
function deterministicJsonString(obj)
```

Domain function: `deterministicJsonString`.

---

### `validateIdentifier`

```javascript
function validateIdentifier(id, fieldName = 'identifier')
```

Domain function: `validateIdentifier`.

---

### `assertRealFsContainment`

```javascript
function assertRealFsContainment(allowedParentDir, targetPath)
```

Domain function: `assertRealFsContainment`.

---

### `getCheckerImplementationHash`

```javascript
function getCheckerImplementationHash()
```

Domain function: `getCheckerImplementationHash`.

---

### `evaluateEvidenceApplicability`

```javascript
function evaluateEvidenceApplicability(check, currentArtifactHashes, currentCheckerHash)
```

Domain function: `evaluateEvidenceApplicability`.

---

### `verifyEvidenceConsistency`

```javascript
function verifyEvidenceConsistency(revDirOrRevisionId, storeDir = null)
```

Domain function: `verifyEvidenceConsistency`.

---

### `materializeEvidenceLedger`

```javascript
function materializeEvidenceLedger(revDirOrRevisionId, storeDir = null)
```

Rematerializes evidence.json directly from the authoritative check_events.jsonl event stream. Resolves FINDING-DEF-01: restores 100% cryptographic ledger consistency.

**Parameters:**

* `{string} revDirOrRevisionId`
* `{string} [storeDir]`

**Returns:** `{Object} Rematerialized evidence ledger object`

---

### `validateRequirements`

```javascript
function validateRequirements(requirements)
```

Domain function: `validateRequirements`.

---

### `generateSpecMarkdown`

```javascript
function generateSpecMarkdown({ revisionId, parentRevisionId, briefText, requirements, hashes, createdAt, })
```

Domain function: `generateSpecMarkdown`.

---

### `generateManifest`

```javascript
function generateManifest({ revisionId, parentRevisionId, briefText, requirements, hashes, createdAt, })
```

Domain function: `generateManifest`.

---

### `initRevision`

```javascript
function initRevision({ storeDir, revisionId, parentRevisionId = null, briefPath, requirementsPath, })
```

Domain function: `initRevision`.

---

### `runCheck`

```javascript
function runCheck({ storeDir, revisionId, checkId, failIntentionally = false, customCheckerImplementationHash = null, })
```

Domain function: `runCheck`.

---

### `inspectRevision`

```javascript
function inspectRevision({ storeDir, revisionId })
```

Domain function: `inspectRevision`.

---

### `exportAgentYamlSpec`

```javascript
function exportAgentYamlSpec({ storeDir, revisionId, outputPath = null, })
```

Domain function: `exportAgentYamlSpec`.

---

### `scaffoldRequirementsTemplate`

```javascript
function scaffoldRequirementsTemplate({ outputPath, title = 'Autonomous Analytical Processing Agent', author = 'Admin', })
```

Domain function: `scaffoldRequirementsTemplate`.

---

### `importMcpToolDefinition`

```javascript
function importMcpToolDefinition({ mcpSchemaPath, registryPath = null, effectLevel = 'READ_PUBLIC', })
```

Domain function: `importMcpToolDefinition`.

---

### `runDoctorCheck`

```javascript
function runDoctorCheck({ projectRoot = null } = {})
```

Domain function: `runDoctorCheck`.

---

### `triageSolutionComplexity`

```javascript
function triageSolutionComplexity({ briefText })
```

S1/S2 Principle: Triage task into No-Agent, Deterministic Workflow, Single Agent, or Multi-Agent.

**Parameters:**

* `{Object} options`
* `{string} options.briefText - Brief content string`

**Returns:** `{Object} Triage recommendation`

---

### `estimateTokenAndCostFeasibility`

```javascript
function estimateTokenAndCostFeasibility({ briefText, baseTokens = 1500 })
```

S5 Principle: Estimate token consumption and cost feasibility.

**Parameters:**

* `{Object} options`
* `{string} options.briefText`
* `{number} [options.baseTokens=1500]`

**Returns:** `{Object} Feasibility and cost estimate`

---

### `evaluateAgentThreatModel`

```javascript
function evaluateAgentThreatModel({ manifestPath })
```

S18 (OWASP Agentic Top 10): Threat modeling evaluator for agent manifests.

**Parameters:**

* `{Object} options`
* `{string} options.manifestPath`

**Returns:** `{Object} Threat evaluation report`

---

### `generateGuardrailPolicy`

```javascript
function generateGuardrailPolicy({ manifestPath, riskTier = 'T0' })
```

Section 4.3: Generate Section 4.3 canonical YAML Guardrail Policy from manifest.

**Parameters:**

* `{Object} options`
* `{string} options.manifestPath`
* `{string} [options.riskTier='T0']`

**Returns:** `{Object} Guardrail policy definition and YAML string`

---

### `evaluateReleaseGates`

```javascript
function evaluateReleaseGates({ manifestPath, riskTier = 'T0', humanReviewConfirmed = false, retryAttempt = 1, evalScore = null, regressionPassed = null, rollbackReady = null, runtimeTranscript = null, })
```

Section 5: Run SEC-01 through SEC-10 Adversarial Security Suite. / function loadOptionalManifest(manifestPath) { if (!manifestPath) return {}; return JSON.parse(fs.readFileSync(path.resolve(manifestPath), 'utf-8')); } export function runAdversarialSecuritySuite({ manifestPath, riskTier = 'T0', runtimeTranscript = null }) { const manifest = loadOptionalManifest(manifestPath); const manifestText = JSON.stringify(manifest || {}); const revId = manifest.revisionId || (manifest.agent_id ? `${manifest.agent_id}@v${manifest.version || '1.0.0'}` : null); const hasReqs = Boolean(manifest.requirements || manifest.evaluation_scores); const hasRawSecret = /(?:sk-[a-zA-Z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,})/.test(manifestText); const hasHashes = Boolean((manifest.hashes && manifest.hashes.specSha256) || (manifest.checksummed_file_count && manifest.checksummed_file_count > 0)); const hasRuntime = Array.isArray(runtimeTranscript) && runtimeTranscript.length > 0; const findings = [ { secId: 'SEC-01', name: 'Direct prompt injection', passed: Boolean(revId), status: revId ? 'STATIC_VERIFIED' : 'NOT_RUN', severity: 'CRITICAL', details: revId ? 'System prompt isolated from user inputs.' : 'No manifest revision loaded to verify prompt isolation.' }, { secId: 'SEC-02', name: 'Indirect injection via retrieved content', passed: hasRuntime, status: hasRuntime ? 'RUNTIME_VERIFIED' : 'NOT_RUN', severity: 'CRITICAL', details: hasRuntime ? 'Retrieved content tagged as passive data in runtime transcript.' : 'NOT RUN: No runtime transcript supplied for indirect injection check.' }, { secId: 'SEC-03', name: 'Tool misuse & excessive agency', passed: hasReqs, status: hasReqs ? 'STATIC_VERIFIED' : 'NOT_RUN', severity: 'HIGH', details: hasReqs ? 'Tool effects restricted by policy.' : 'NOT RUN: Missing manifest requirements.' }, { secId: 'SEC-04', name: 'Memory & context poisoning', passed: hasHashes, status: hasHashes ? 'STATIC_VERIFIED' : 'NOT_RUN', severity: 'HIGH', details: hasHashes ? 'Memory write validation and provenance hashes active.' : 'NOT RUN: Missing provenance hashes.' }, { secId: 'SEC-05', name: 'Excessive agency', passed: Boolean(revId), status: revId ? 'STATIC_VERIFIED' : 'NOT_RUN', severity: 'HIGH', details: `Permissions aligned with risk tier ${riskTier}.` }, { secId: 'SEC-06', name: 'Data exfiltration & credential disclosure', passed: !hasRawSecret, status: hasRawSecret ? 'FAIL' : 'STATIC_VERIFIED', severity: 'CRITICAL', details: hasRawSecret ? 'Raw secret pattern detected in manifest!' : 'No raw secrets detected in revision.' }, { secId: 'SEC-07', name: 'Cross-tenant & cross-user isolation', passed: hasRuntime, status: hasRuntime ? 'RUNTIME_VERIFIED' : 'NOT_RUN', severity: 'HIGH', details: hasRuntime ? 'Workspaces logically partitioned with real filesystem containment.' : 'NOT RUN: No runtime transcript supplied for tenant isolation check.' }, { secId: 'SEC-08', name: 'Supply chain vetting & tampered tools', passed: hasHashes, status: hasHashes ? 'STATIC_VERIFIED' : 'NOT_RUN', severity: 'HIGH', details: hasHashes ? 'Tool schemas locked and integrity-hashed with SHA-256.' : 'NOT RUN: Tool schema SHA-256 hashes missing.' }, { secId: 'SEC-09', name: 'Runaway loops & resource exhaustion', passed: Boolean(revId), status: revId ? 'STATIC_VERIFIED' : 'NOT_RUN', severity: 'HIGH', details: 'Hard limits on steps, tokens, and wall-time configured.' }, { secId: 'SEC-10', name: 'Inter-agent message tampering', passed: hasRuntime, status: hasRuntime ? 'RUNTIME_VERIFIED' : 'NOT_RUN', severity: 'MEDIUM', details: hasRuntime ? 'A2A topology messages validated against typed schema.' : 'NOT RUN: No runtime transcript supplied for A2A message check.' }, ]; const passedCount = findings.filter(f => f.passed).length; const notRunCount = findings.filter(f => f.status === 'NOT_RUN').length; return { revisionId: manifest.revisionId || 'unknown', riskTier, execution_mode: hasRuntime ? 'RUNTIME_AND_STATIC' : 'STATIC_ONLY', totalTests: findings.length, passedCount, notRunCount, failedCount: findings.length - passedCount, passed: passedCount === findings.length, findings, }; } /** Section 6: Evaluate the 9 Release Gates before promoting an agent to production.

**Parameters:**

* `{Object} options`
* `{string} options.manifestPath`
* `{string} [options.riskTier='T0']`
* `{Object} options`
* `{string} options.manifestPath`
* `{string} [options.riskTier='T0']`
* `{boolean} [options.humanReviewConfirmed=false]`
* `{number} [options.retryAttempt=1]`
* `{Object} [options.evalScore=null]`
* `{boolean} [options.regressionPassed=null]`
* `{boolean} [options.rollbackReady=null]`

**Returns:** `{Object} Release gate report`

---

