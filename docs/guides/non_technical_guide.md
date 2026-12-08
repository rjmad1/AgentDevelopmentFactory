# Non-Technical User Guide — Building & Reviewing AI Assistants Without Code

Welcome! This guide is written for **business leaders, product managers, operations teams, compliance reviewers, and domain experts**—no coding or AI engineering background required.

> **Looking for developer or architecture docs?** All technical specifications, CLI references, and system diagrams remain intact in the **Guides & Operations**, **Platform Architecture**, and **API Reference** sections.

---

## 1. What Does Agent Development Factory Do?

Imagine you want an AI assistant to help your team—for example, checking spreadsheets for errors, reviewing customer support answers against your help center, or flagging risky contract clauses.

Normally, building an AI assistant requires a developer to write custom code, connect paid AI services, and hope the assistant doesn't make things up or leak private data.

**Agent Development Factory (ADF)** gives you a simple, guided web workspace where you:

1. **Describe what you want in plain English** (or pick a ready-made industry template).
2. **Review and approve the assistant's rules** (what it is allowed to do and what it must never do).
3. **Run an automatic safety & quality check** with one click.
4. **Sign off personally** before the assistant is allowed to run.

### Three Promises Built Into Every Assistant

- **No Surprise Bills (\$0.00 Guarantee):** Every assistant built here is locked to a **\$0.00 spending limit**—it will never rack up cloud AI charges.
- **No Guessing Behind Your Back:** Rules you approve are marked green (**CONFIRMED**). Ideas the system suggests are marked yellow (**PROPOSED**) and never take effect unless you approve them.
- **Safety Checks Before Launch:** Before any assistant can go live, it is automatically tested against common mistakes, data leaks, and misuse—and waits for your final sign-off.

---

## 2. Quick Start: Your First Assistant in 5 Minutes

When you open the web app, make sure the toggle in the top-right bar is set to **🌟 Simple Guide** (it is on by default). This hides engineering details and shows only plain-English controls.

```
[ 1. Define Goal ] ──▶ [ 2. Team & Tools ] ──▶ [ 3. Safety & Privacy ] ──▶ [ 4. Review & Launch ] ──▶ [ 5. Live Console ]
                                                                                                                  │
                                       (Optional shortcut: start from 6. User Guide & Docs ───────────────────────┘)
```

### Fast-Track Option A: Connect Your Own AI Key (Optional BYOK — 30 Seconds)

You **do not need an account or login** to open Agent Development Factory and build agents. By default, everything runs in **Built-in Free Local** mode at **\$0.00**.

If you want to power your agents with an external AI brain (including **100% free-tier** cloud models), use the **🔑 Optional: Connect a Free AI Key (BYOK)** card right at the top of Step 1 or click **🔑 AI Brain: Free Local** in the top bar:

| AI Provider | Cost | Where to Get Your Key (1-Click Link) | How to Connect &amp; Test |
| :--- | :--- | :--- | :--- |
| **Google Gemini (AI Studio)** | Free Tier Available | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Sign in with Google → **Create API key** → Paste &amp; click **🧪 Test Key Live** |
| **Groq Cloud (Llama / Qwen)** | Free Tier • Ultra-Fast | [console.groq.com/keys](https://console.groq.com/keys) | Sign up free → **Create API Key** → Paste &amp; click **🧪 Test Key Live** |
| **OpenRouter (100+ Models)** | `:free` Models Included | [openrouter.ai/keys](https://openrouter.ai/keys) | Sign in → **Create Key** → Paste &amp; click **🧪 Test Key Live** |
| **Mistral AI (La Plateforme)** | Free Experiment Tier | [console.mistral.ai/api-keys](https://console.mistral.ai/api-keys) | Sign in → Experiment tier → **Create new key** → Paste &amp; Test |
| **Hugging Face (Inference)** | Free Token | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) | Sign in → **Create new token** (`hf_...`) → Paste &amp; Test |
| **OpenAI (GPT-4o / o-series)** | Pay-As-You-Go | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | Sign in → **Create new secret key** → Paste &amp; Test |
| **Anthropic (Claude)** | Pay-As-You-Go | [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys) | Sign in → **Create Key** → Paste &amp; Test |

> **Zero Cognitive Load, Live Testing &amp; Privacy:**
> - Paste a raw key (`AIza...`, `gsk_...`, `hf_...`, `sk-...`) **or** a `.env` line (`GEMINI_API_KEY=...`) — the app auto-detects the provider automatically.
> - Click **🧪 Test Key Live** inside the modal before saving to run a minimal 10-token smoke test and confirm your key works end-to-end.
> - **Privacy &amp; Rate Limits:** Your key stays **strictly inside your browser (`localStorage`)** and is never saved on the server. Note that free cloud tiers have request limits (`429` if exceeded) and may log prompts—keep confidential or PII data on **Free Local**.

### Fast-Track Option B: Start From a Ready-Made Industry Blueprint

Don't want to write instructions from scratch?

1. Click **📚 Docs & Recipes** in the top bar (or **6. User Guide & Docs** on the left).
2. Open the **🏭 Multi-Industry Agent Recipes** tab.
3. Pick your industry (*Finance, Healthcare, Retail, Security, Manufacturing,* or *Legal*).
4. Click **🚀 Load Blueprint into Factory**.

The app automatically fills in the goal, recommended setup, and starter rules for you in Step 1.

---

## 3. Step-by-Step Walkthrough

### Step 1: Define Your Goal (`1. Define Goal`)

Tell the assistant what job you want it to do, just as you would explain it to a new team member.

1. **Describe Your Goal:** Type a short description in the **Describe What Your Assistant Should Do** box (or choose an example from **Load Sample Objective...**).
2. **Attach Reference Files (Optional):** Drag and drop any policies, checklists, or sample spreadsheets you want the assistant to follow.
3. **Click the Single Main Button:** Press **⚡ Analyze & Prepare Assistant**.
   - In one click, the platform checks how complex your request is, confirms it fits within the **\$0.00 free budget**, and drafts a table of **Assistant Rules & Behavioral Contracts**.
4. **Review Your Rules:**
   - Green **CONFIRMED** = active rules you approve.
   - Yellow **PROPOSED** = suggestions from the system. Click **Toggle / Confirm** on any row to accept or pause a rule, or click **+ Add Custom Rule** to write your own.
5. Click **Next Step: Choose Team & Tools →**.

---

### Step 2: Choose How Your Assistant Works (`2. Team & Tools`)

Pick the working style that best fits your task:

| Working Style | Best For | Everyday Analogy |
| :--- | :--- | :--- |
| **👥 Team Lead & Specialists** | Multi-part projects (e.g., research + summary + audit) | A project manager delegating tasks to specialists |
| **🔍 Creator & Quality Reviewer** | High-accuracy work where mistakes are costly | A writer paired with an independent editor |
| **⚡ Direct Step-by-Step Chain** | Fast, repeatable tasks with fixed steps | An assembly line with no detours |

You can also inspect which tools the assistant is allowed to use (for example, reading local files vs. creating reports). When ready, click **Next Step: Safety & Privacy →**.

---

### Step 3: Set Safety & Privacy Boundaries (`3. Safety & Privacy`)

Decide what guardrails protect your business and data:

- **Risk Level:** Choose how cautious the assistant should be (from *Read-Only Helper* up to *Strict Regulated Workflow*).
- **Privacy & Spending Switches:** Toggle protections such as:
  - Masking personal details (names, emails, account numbers).
  - Blocking unauthorized file changes or external network calls.
  - Enforcing the **\$0.00 spend limit**.

When your boundaries look right, click **Next Step: Quality Audit & Launch →**.

---

### Step 4: Quality Review & Personal Sign-Off (`4. Review & Launch`)

Before your assistant is allowed to run, verify that it is safe and accurate:

1. Click the single main button: **🚀 Run Complete Pre-Flight Verification**.
   - The platform automatically runs all **9 Readiness Gates**, **10 Safety & Anti-Hacking Tests**, and an **Independent Quality Audit** in one pass.
2. When checks pass, the button updates to **✍️ Personal Approval Signoff (Gate 8)**.
3. Click it, enter your name/role in the pop-up window, and click **Grant Approval & Launch**.

> **Why is personal sign-off required?** Automated tests check technical safety, but **only a human** should authorize an assistant to take action on your behalf.

---

### Step 5: Monitor & Refresh (`5. Live Console`)

Once launched, the **Live Console** gives you a single dashboard to see that everything is healthy:

- **Green Health Indicators:** Confirm the assistant and its local services are running smoothly.
- **One-Click Refresh:** Click **🔄 Refresh All Diagnostics** anytime to update system health, workload status, and recent activity logs together.
- *(Note: The **🧪 Advanced SRE Diagnostic Simulators** section at the bottom is for IT/operations testing—you do not need to touch it during normal use.)*

---

## 4. Plain-English Glossary

If you switch to **⚙️ Technical Details** mode or talk with your engineering team, here is what common terms mean:

| Term in the App | Plain-English Meaning |
| :--- | :--- |
| **Behavioral Contract / Rule** | A clear "must do" or "must never do" instruction for the assistant. |
| **CONFIRMED vs. PROPOSED** | Approved by a human (**CONFIRMED**) vs. suggested by the tool (**PROPOSED**). |
| **Guardrails** | Built-in safety fences that block bad inputs, protect private data, and stop unauthorized actions. |
| **Release Gates (1–9)** | A 9-point pre-flight checklist the assistant must pass before launch. |
| **Red Team / Anti-Hacking Test** | Simulated trick questions and attacks used to prove the assistant cannot be fooled. |
| **HITL (Human-in-the-Loop) Signoff** | The final human approval step before an assistant is allowed to operate. |
| **\$0.00 Spend Ceiling** | A hard lock ensuring the assistant runs locally at zero API cost. |

---

## 5. Frequently Asked Questions

**Do I need to know how to code?**  
No. Using **🌟 Simple Guide** mode and the **Multi-Industry Blueprints**, you can define goals, approve rules, run verification, and sign off on launch entirely through buttons and plain English.

**Will this cost money or send my company files to external AI providers?**  
No. The platform enforces a **\$0.00 spend ceiling** and is designed to run locally without sending private documents to paid cloud APIs.

**What if I make a mistake while setting up rules?**  
Nothing goes live until you pass Step 4 and complete the **Personal Approval Signoff**. You can return to Step 1 at any time, adjust rules, or click **Create Another Assistant** in Step 5 to start fresh.
