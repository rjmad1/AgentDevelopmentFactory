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
