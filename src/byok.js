/**
 * Zero-Dependency BYOK (Bring Your Own Key) Provider Catalog & Key Absorber.
 * Parses pasted keys or .env snippets, auto-detects providers, and never stores raw keys on disk.
 */

export const BYOK_PROVIDERS = [
  {
    id: 'local-free',
    name: 'Built-in Free Local / Simulation',
    badge: 'Free • No Key Needed',
    envVarName: 'OLLAMA_HOST',
    keyPrefix: '',
    keyUrl: '',
    modelsEndpoint: null,
    steps: [
      'No account or API key required — works immediately out of the box.',
      'Uses deterministic local rules and optional local Ollama models at $0.00 cost.',
    ],
  },
  {
    id: 'gemini',
    name: 'Google Gemini (AI Studio)',
    badge: 'Free Tier Available',
    envVarName: 'GEMINI_API_KEY',
    keyPrefix: 'AIza',
    keyUrl: 'https://aistudio.google.com/apikey',
    modelsEndpoint: 'https://generativelanguage.googleapis.com/v1beta/models',
    steps: [
      'Open Google AI Studio using the button below and sign in with any Google account.',
      'Click "Create API key" (free tier requires no credit card for standard limits).',
      'Copy the key (starts with AIza...) and paste it below.',
    ],
  },
  {
    id: 'groq',
    name: 'Groq Cloud (Llama / Qwen)',
    badge: 'Free Tier • Ultra-Fast',
    envVarName: 'GROQ_API_KEY',
    keyPrefix: 'gsk_',
    keyUrl: 'https://console.groq.com/keys',
    modelsEndpoint: 'https://api.groq.com/openai/v1/models',
    steps: [
      'Open Groq Console using the button below and sign up for a free account.',
      'Click "Create API Key" and copy the generated token (starts with gsk_...).',
      'Paste the key (or a GROQ_API_KEY=... line) into the box below.',
    ],
  },
  {
    id: 'openrouter',
    name: 'OpenRouter (100+ Models)',
    badge: 'Free Models Included',
    envVarName: 'OPENROUTER_API_KEY',
    keyPrefix: 'sk-or-',
    keyUrl: 'https://openrouter.ai/keys',
    modelsEndpoint: 'https://openrouter.ai/api/v1/models',
    steps: [
      'Open OpenRouter Keys using the button below and sign in.',
      'Click "Create Key" (supports many :free models with zero spend).',
      'Paste the key (starts with sk-or-...) into the box below.',
    ],
  },
  {
    id: 'mistral',
    name: 'Mistral AI (La Plateforme)',
    badge: 'Free Experiment Tier',
    envVarName: 'MISTRAL_API_KEY',
    keyPrefix: '',
    keyUrl: 'https://console.mistral.ai/api-keys',
    modelsEndpoint: 'https://api.mistral.ai/v1/models',
    steps: [
      'Open Mistral Console using the button below and select the free Experiment plan.',
      'Click "Create new key" and copy your key.',
      'Paste the key (or MISTRAL_API_KEY=...) below.',
    ],
  },
  {
    id: 'huggingface',
    name: 'Hugging Face (Inference)',
    badge: 'Free Token',
    envVarName: 'HF_TOKEN',
    keyPrefix: 'hf_',
    keyUrl: 'https://huggingface.co/settings/tokens',
    modelsEndpoint: 'https://huggingface.co/api/whoami-v2',
    steps: [
      'Open Hugging Face Access Tokens and sign in free.',
      'Click "+ Create new token" with Read / Inference permissions (starts with hf_...).',
      'Paste the token (or HF_TOKEN=...) below.',
    ],
  },
  {
    id: 'openai',
    name: 'OpenAI (GPT-4o / o-series)',
    badge: 'Pay-As-You-Go',
    envVarName: 'OPENAI_API_KEY',
    keyPrefix: 'sk-',
    keyUrl: 'https://platform.openai.com/api-keys',
    modelsEndpoint: 'https://api.openai.com/v1/models',
    steps: [
      'Open OpenAI API Keys using the button below and sign in.',
      'Click "+ Create new secret key", copy it (starts with sk-...), and paste below.',
    ],
  },
  {
    id: 'anthropic',
    name: 'Anthropic (Claude)',
    badge: 'Pay-As-You-Go',
    envVarName: 'ANTHROPIC_API_KEY',
    keyPrefix: 'sk-ant-',
    keyUrl: 'https://console.anthropic.com/settings/keys',
    modelsEndpoint: 'https://api.anthropic.com/v1/models',
    steps: [
      'Open Anthropic Console Keys using the button below and sign in.',
      'Click "Create Key", copy the token (starts with sk-ant-...), and paste below.',
    ],
  },
];

/**
 * Extracts a clean API key from raw text, `.env` lines, `export` statements, or `Bearer` headers.
 * @param {string} rawInput
 * @returns {string}
 */
export function extractCleanKey(rawInput) {
  if (!rawInput || typeof rawInput !== 'string') return '';
  let text = rawInput.trim();
  // Handle `.env` or `export VAR=value` lines
  const eqMatch = text.match(/^(?:export\s+)?[A-Z0-9_]+\s*=\s*(.+)$/i);
  if (eqMatch) {
    text = eqMatch[1].trim();
  }
  // Strip wrapping quotes or Bearer prefix
  text = text.replace(/^Bearer\s+/i, '').replace(/^['"]|['"]$/g, '').trim();
  // Take first non-whitespace token if trailing comments exist
  return text.split(/\s+/)[0] || '';
}

/**
 * Auto-detects provider from key prefix; falls back to preferredProvider.
 * @param {string} cleanKey
 * @param {string} [preferredProvider='gemini']
 * @returns {Object}
 */
export function detectByokProvider(cleanKey, preferredProvider = 'gemini') {
  if (cleanKey.startsWith('AIza')) return BYOK_PROVIDERS.find(p => p.id === 'gemini');
  if (cleanKey.startsWith('gsk_')) return BYOK_PROVIDERS.find(p => p.id === 'groq');
  if (cleanKey.startsWith('hf_')) return BYOK_PROVIDERS.find(p => p.id === 'huggingface');
  if (cleanKey.startsWith('sk-ant-')) return BYOK_PROVIDERS.find(p => p.id === 'anthropic');
  if (cleanKey.startsWith('sk-or-')) return BYOK_PROVIDERS.find(p => p.id === 'openrouter');
  if (cleanKey.startsWith('sk-')) return BYOK_PROVIDERS.find(p => p.id === 'openai');
  return BYOK_PROVIDERS.find(p => p.id === preferredProvider) || BYOK_PROVIDERS[1];
}

/**
 * Masks an API key so the raw secret is never echoed back or logged.
 * @param {string} key
 * @returns {string}
 */
export function maskApiKey(key) {
  if (!key || key.length < 10) return '****';
  return `${key.slice(0, 6)}...${key.slice(-4)}`;
}

/**
 * Absorbs and validates a user-supplied LLM API key without persisting or echoing the raw secret.
 * @param {string} rawInput
 * @param {string} [preferredProvider='gemini']
 * @returns {Object}
 */
export function absorbApiKey(rawInput, preferredProvider = 'gemini') {
  if (preferredProvider === 'local-free' && (!rawInput || !rawInput.trim())) {
    const local = BYOK_PROVIDERS[0];
    return {
      valid: true,
      provider: local.id,
      providerName: local.name,
      envVarName: local.envVarName,
      maskedKey: 'LOCAL_FREE',
      cleanKey: '',
      message: 'Using built-in Free Local / Simulation mode ($0.00 cost).',
    };
  }

  const cleanKey = extractCleanKey(rawInput);
  if (!cleanKey || cleanKey.length < 16 || /\s/.test(cleanKey)) {
    return {
      valid: false,
      provider: preferredProvider,
      message: 'Please paste a valid API key (minimum 16 characters, no spaces).',
    };
  }

  const provider = detectByokProvider(cleanKey, preferredProvider);
  return {
    valid: true,
    provider: provider.id,
    providerName: provider.name,
    envVarName: provider.envVarName,
    maskedKey: maskApiKey(cleanKey),
    cleanKey,
    message: `Detected ${provider.name} (${maskApiKey(cleanKey)}). Bound as ${provider.envVarName}.`,
  };
}

/**
 * Optionally probes the provider's lightweight /models endpoint to confirm live key validity.
 * @param {Object} absorbed - Output of absorbApiKey()
 * @returns {Promise<{liveVerified: boolean, liveStatus: string}>}
 */
export async function probeByokProviderLive(absorbed) {
  const provider = BYOK_PROVIDERS.find(p => p.id === absorbed.provider);
  if (!provider || !provider.modelsEndpoint || !absorbed.cleanKey) {
    return { liveVerified: false, liveStatus: 'OFFLINE_FORMAT_ONLY' };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 4000);
  try {
    let url = provider.modelsEndpoint;
    const headers = {};
    if (provider.id === 'gemini') {
      url = `${url}?key=${encodeURIComponent(absorbed.cleanKey)}`;
    } else if (provider.id === 'anthropic') {
      headers['x-api-key'] = absorbed.cleanKey;
      headers['anthropic-version'] = '2023-06-01';
    } else {
      headers['Authorization'] = `Bearer ${absorbed.cleanKey}`;
    }

    const resp = await fetch(url, { method: 'GET', headers, signal: controller.signal });
    if (resp.ok) {
      return { liveVerified: true, liveStatus: 'LIVE_VERIFIED' };
    }
    return { liveVerified: false, liveStatus: `PROVIDER_HTTP_${resp.status}` };
  } catch {
    return { liveVerified: false, liveStatus: 'NETWORK_UNREACHABLE_FORMAT_VALID' };
  } finally {
    clearTimeout(timer);
  }
}

/**
 * Executes a minimal live inference smoke test against the selected BYOK provider.
 * Never logs or returns the raw API key.
 * @param {Object} absorbed - Output of absorbApiKey()
 * @returns {Promise<{ok: boolean, latencyMs: number, sampleOutput: string, status: string}>}
 */
export async function testByokPrompt(absorbed) {
  const started = Date.now();
  if (!absorbed.valid || !absorbed.cleanKey || absorbed.provider === 'local-free') {
    return {
      ok: true,
      latencyMs: 1,
      sampleOutput: 'READY (Built-in Free Local Simulation)',
      status: 'LOCAL_FREE_OK',
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    let url = '';
    const headers = { 'Content-Type': 'application/json' };
    let payload = {};

    if (absorbed.provider === 'gemini') {
      url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=${encodeURIComponent(absorbed.cleanKey)}`;
      payload = { contents: [{ parts: [{ text: 'Reply with only the single word: READY' }] }] };
    } else if (absorbed.provider === 'groq') {
      url = 'https://api.groq.com/openai/v1/chat/completions';
      headers.Authorization = `Bearer ${absorbed.cleanKey}`;
      payload = { model: 'llama-3.1-8b-instant', messages: [{ role: 'user', content: 'Reply with only: READY' }], max_tokens: 10 };
    } else if (absorbed.provider === 'openrouter') {
      url = 'https://openrouter.ai/api/v1/chat/completions';
      headers.Authorization = `Bearer ${absorbed.cleanKey}`;
      payload = { model: 'meta-llama/llama-3.1-8b-instruct:free', messages: [{ role: 'user', content: 'Reply with only: READY' }], max_tokens: 10 };
    } else if (absorbed.provider === 'mistral') {
      url = 'https://api.mistral.ai/v1/chat/completions';
      headers.Authorization = `Bearer ${absorbed.cleanKey}`;
      payload = { model: 'mistral-small-latest', messages: [{ role: 'user', content: 'Reply with only: READY' }], max_tokens: 10 };
    } else if (absorbed.provider === 'openai') {
      url = 'https://api.openai.com/v1/chat/completions';
      headers.Authorization = `Bearer ${absorbed.cleanKey}`;
      payload = { model: 'gpt-4o-mini', messages: [{ role: 'user', content: 'Reply with only: READY' }], max_tokens: 10 };
    } else if (absorbed.provider === 'anthropic') {
      url = 'https://api.anthropic.com/v1/messages';
      headers['x-api-key'] = absorbed.cleanKey;
      headers['anthropic-version'] = '2023-06-01';
      payload = { model: 'claude-3-5-haiku-latest', max_tokens: 10, messages: [{ role: 'user', content: 'Reply with only: READY' }] };
    } else {
      // Hugging Face whoami check
      const live = await probeByokProviderLive(absorbed);
      return {
        ok: live.liveVerified,
        latencyMs: Date.now() - started,
        sampleOutput: live.liveVerified ? 'READY (Hugging Face Token Verified)' : live.liveStatus,
        status: live.liveStatus,
      };
    }

    const resp = await fetch(url, {
      method: 'POST',
      headers,
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
    const latencyMs = Date.now() - started;
    if (!resp.ok) {
      return {
        ok: false,
        latencyMs,
        sampleOutput: resp.status === 429 ? 'Rate limited (429) — try another free provider or wait 60s.' : `Provider returned HTTP ${resp.status}`,
        status: `HTTP_${resp.status}`,
      };
    }
    const json = await resp.json();
    const text =
      json?.choices?.[0]?.message?.content ||
      json?.candidates?.[0]?.content?.parts?.[0]?.text ||
      json?.content?.[0]?.text ||
      'READY';
    return {
      ok: true,
      latencyMs,
      sampleOutput: String(text).trim().slice(0, 80),
      status: 'LIVE_PROMPT_VERIFIED',
    };
  } catch (err) {
    return {
      ok: false,
      latencyMs: Date.now() - started,
      sampleOutput: `Connection error: ${err.name === 'AbortError' ? 'Timed out (8s)' : 'Network unreachable'}`,
      status: 'NETWORK_ERROR',
    };
  } finally {
    clearTimeout(timer);
  }
}
