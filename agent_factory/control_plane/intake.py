"""
Request Intake, Requirements Decomposition, Solution Triage, and Cost Estimator Engine.
Synthesised against S1 (Anthropic Effective Agents), S2 (OpenAI Practical Guide), and S5 (Anthropic Multi-Agent).
"""

from enum import Enum
import re
import uuid
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

from agent_factory.specs.schema import (
    UniversalAgentSpec,
    InputParameter,
    OutputParameter,
    PolicySpec,
    LimitsSpec,
    StateSpec,
    AcceptanceSpec,
    EffectLevel,
    RiskClassification,
)


class SolutionType(str, Enum):
    NO_AGENT = "no_agent"
    DETERMINISTIC_WORKFLOW = "deterministic_workflow"
    AUTONOMOUS_AGENT = "autonomous_agent"
    MULTI_AGENT_SYSTEM = "multi_agent_system"


class SolutionTriageResult(BaseModel):
    solution_type: SolutionType
    reasoning: str
    token_multiplier: float
    recommended_pattern: str
    simplicity_rationale: str


class CostFeasibilityEstimate(BaseModel):
    token_budget: int
    projected_tokens_per_run: int
    projected_cost_usd: float
    is_feasible: bool
    feasibility_status: str
    recommendation: str


class ClarificationQuestion(BaseModel):
    field: str
    question: str
    options: Optional[List[str]] = None
    impact_on_build: str


class ClarificationResult(BaseModel):
    is_complete: bool
    questions: List[ClarificationQuestion]
    extracted_intent: Dict[str, Any]


class IntakeResult(BaseModel):
    project_id: str
    agent_id: str
    risk_level: RiskClassification
    spec: UniversalAgentSpec
    triage: Optional[SolutionTriageResult] = None
    cost_estimate: Optional[CostFeasibilityEstimate] = None


class RequestIntake:
    """Decomposes raw user requests into validated Universal Agent Specifications with triage & feasibility."""

    @classmethod
    def detect_domain_archetype(cls, prompt: str) -> str:
        """Classifies prompt into a supported synthesis archetype."""
        lower = prompt.lower()
        if any(k in lower for k in ["nginx", "access log", "log parser", "5xx", "errors per hour"]):
            return "log_parser"
        if any(k in lower for k in ["support triage", "support email", "refund", "chargeback", "shipping delay", "consumer forum", "complaint"]):
            return "support_triage"
        if any(k in lower for k in ["knowledge document", "knowledge base", "citation", "grounded", "corpus", "markdown", "faq", "wiki"]):
            return "knowledge_document"
        return "data_anomaly"

    @classmethod
    def triage_solution_complexity(cls, prompt: str) -> SolutionTriageResult:
        """
        S1/S2 Principle: 'Use the simplest solution that works.'
        Evaluates whether a problem needs No Agent, a Deterministic Workflow, a Single Agent, or Multi-Agent.
        """
        lower = prompt.lower()

        # Check for NO_AGENT (Static calculations, regex, SQL queries, pure scripts)
        if any(k in lower for k in ["regex", "calculate sum", "sql query", "csv to json", "parse timestamp", "math formula"]):
            return SolutionTriageResult(
                solution_type=SolutionType.NO_AGENT,
                reasoning="Task has zero semantic ambiguity and can be resolved deterministically without an LLM.",
                token_multiplier=0.0,
                recommended_pattern="deterministic_script",
                simplicity_rationale="S1/S2: Zero token expenditure and zero latency variance. Avoid unnecessary agent abstraction."
            )

        # Check for MULTI_AGENT_SYSTEM (Disparate specialist roles, adversarial review, parallel fleet)
        if any(k in lower for k in ["multi-agent", "team of agents", "critic and generator", "swarm", "parallel fleet", "specialist roles"]):
            return SolutionTriageResult(
                solution_type=SolutionType.MULTI_AGENT_SYSTEM,
                reasoning="Task specifies independent peer agents, adversarial verification, or fanned-out specialist roles.",
                token_multiplier=15.0,  # S5: Anthropic Multi-Agent research indicates ~15x token consumption
                recommended_pattern="orchestrator_worker",
                simplicity_rationale="S5: High token cost (~15x chat baseline). Verify high-value justification before deployment."
            )

        # Check for DETERMINISTIC_WORKFLOW (Sequential DAG, step-by-step pipeline without branch ambiguity)
        if any(k in lower for k in ["step 1", "pipeline", "etl", "sequential", "daily report pipeline", "download and extract"]):
            return SolutionTriageResult(
                solution_type=SolutionType.DETERMINISTIC_WORKFLOW,
                reasoning="Task follows a fixed sequence of known operational steps with predictable control flow.",
                token_multiplier=1.0,
                recommended_pattern="prompt_chain",
                simplicity_rationale="S1/S2: Fixed DAG reduces tool execution failures and context window drift."
            )

        # Default: AUTONOMOUS_AGENT (Dynamic observation-action loop needed)
        return SolutionTriageResult(
            solution_type=SolutionType.AUTONOMOUS_AGENT,
            reasoning="Task requires dynamic tool invocation, exploratory data retrieval, or variable decision paths.",
            token_multiplier=2.5,
            recommended_pattern="single_agent",
            simplicity_rationale="S1/S2: Bounded single agent with discrete tool effect permissions."
        )

    @classmethod
    def estimate_feasibility_and_cost(
        cls,
        prompt: str,
        solution_type: Optional[SolutionType] = None,
        base_tokens: int = 1500,
        model_cost_per_million: float = 0.0,  # Default 0.0 for zero-cost local / free-tier
    ) -> CostFeasibilityEstimate:
        """
        S5 Principle: Estimates token overhead and cost before code synthesis.
        """
        if solution_type is None:
            triage = cls.triage_solution_complexity(prompt)
            solution_type = triage.solution_type

        multiplier = {
            SolutionType.NO_AGENT: 0.0,
            SolutionType.DETERMINISTIC_WORKFLOW: 1.0,
            SolutionType.AUTONOMOUS_AGENT: 2.5,
            SolutionType.MULTI_AGENT_SYSTEM: 15.0,
        }.get(solution_type, 2.5)

        projected_tokens = int(base_tokens * multiplier)
        projected_cost = (projected_tokens / 1_000_000.0) * model_cost_per_million

        # Feasibility bounds: Reject excessive token runs beyond max budget
        token_budget = 8000
        is_feasible = projected_tokens <= 50_000

        if solution_type == SolutionType.NO_AGENT:
            status = "OPTIMAL_ZERO_COST"
            rec = "Execute via pure standard library script; bypass LLM entirely."
        elif projected_tokens > token_budget * 2:
            status = "HIGH_TOKEN_WARNING"
            rec = f"Multi-agent architecture projected at ~{projected_tokens} tokens (~15x baseline). Consider simplifying to single agent."
        else:
            status = "FEASIBLE"
            rec = f"Solution type '{solution_type.value}' is within acceptable token boundaries (~{projected_tokens} tokens)."

        return CostFeasibilityEstimate(
            token_budget=token_budget,
            projected_tokens_per_run=projected_tokens,
            projected_cost_usd=round(projected_cost, 4),
            is_feasible=is_feasible,
            feasibility_status=status,
            recommendation=rec,
        )

    @classmethod
    def clarify_intent(cls, prompt: str) -> ClarificationResult:
        """
        Layer 1: Intent capture and clarification.
        Asks only the questions that change the build: goal, users, systems touched, risk level, success criteria.
        """
        lower = prompt.lower()
        questions = []
        extracted = {}

        # 1. Goal / users
        if len(prompt.strip()) < 20:
            questions.append(ClarificationQuestion(
                field="goal_clarification",
                question="What specific outcome or deliverable should the agent generate?",
                options=["Analytical Report", "Processed Data Artifact", "Notification Alert", "Automated Action"],
                impact_on_build="Determines primary output parameter format and acceptance criteria."
            ))
        else:
            extracted["goal"] = prompt.strip()

        # 2. Systems touched
        if not any(k in lower for k in ["csv", "json", "api", "database", "file", "web", "repo"]):
            questions.append(ClarificationQuestion(
                field="systems_touched",
                question="Which systems or data formats will this agent need to read or write?",
                options=["Local Files (CSV/JSON)", "HTTP REST APIs", "Database / SQLite", "Git Repository"],
                impact_on_build="Determines required tool capabilities and effect level permissions."
            ))
        else:
            extracted["systems_touched"] = [k for k in ["csv", "json", "api", "database", "file", "web", "repo"] if k in lower]

        # 3. Autonomy / Risk level
        if not any(k in lower for k in ["draft", "read-only", "approve", "autonomous", "delete", "write"]):
            questions.append(ClarificationQuestion(
                field="autonomy_level",
                question="What authority boundary should govern this agent's actions?",
                options=["Draft Only (Local files, no external change)", "Read-Only (Public / private inspection)", "Write with Human Approval"],
                impact_on_build="Sets PolicySpec mode, RiskClassification, and approval gate tokens."
            ))

        return ClarificationResult(
            is_complete=len(questions) == 0,
            questions=questions,
            extracted_intent=extracted,
        )

    @classmethod
    def process_request(
        cls,
        prompt: str,
        owner: str = "Admin",
        forced_risk: Optional[RiskClassification] = None,
        spec_overrides: Optional[Dict[str, Any]] = None,
    ) -> IntakeResult:
        overrides = spec_overrides or {}
        # Determine slug and identifiers
        slug_match = re.sub(r"[^a-zA-Z0-9_]+", "_", prompt.lower()[:30]).strip("_")
        agent_id = slug_match if slug_match else f"agent_{uuid.uuid4().hex[:8]}"
        project_id = f"proj_{uuid.uuid4().hex[:10]}"

        # Risk Classification Heuristics + Server-Side Policy Escalation
        lower_prompt = prompt.lower()
        archetype = cls.detect_domain_archetype(prompt)
        is_customer_financial = archetype == "support_triage" or any(
            k in lower_prompt for k in ["refund", "customer email", "chargeback", "payment", "order value", "card number"]
        )

        requested_tier = str(overrides.get("risk_tier") or "").upper()
        if forced_risk:
            risk = forced_risk
        elif any(k in lower_prompt for k in ["delete", "spend", "money", "payment", "publish", "send email", "telegram"]):
            risk = RiskClassification.HIGH
        elif is_customer_financial or requested_tier in ("T2", "T3") or any(k in lower_prompt for k in ["private", "modify", "database", "write remote"]):
            risk = RiskClassification.MEDIUM if requested_tier != "T3" else RiskClassification.HIGH
        elif requested_tier == "T1":
            risk = RiskClassification.LOW
        else:
            risk = RiskClassification.LOW

        # Server-side policy enforcement: never allow customer-facing financial agents to remain T0/public_or_synthetic
        effective_tier = requested_tier if requested_tier in ("T0", "T1", "T2", "T3") else (
            "T2" if risk == RiskClassification.MEDIUM else ("T3" if risk == RiskClassification.HIGH else "T0")
        )
        if is_customer_financial and effective_tier in ("T0", "T1"):
            effective_tier = "T2"
            if risk == RiskClassification.LOW:
                risk = RiskClassification.MEDIUM

        # Define policy permissions based on risk & operator selection
        permitted_effects = [EffectLevel.READ_PUBLIC, EffectLevel.WRITE_LOCAL_DRAFT]
        if risk in (RiskClassification.MEDIUM, RiskClassification.HIGH):
            permitted_effects.append(EffectLevel.READ_PRIVATE)
        if str(overrides.get("permission_level") or "") == "workspace_write":
            permitted_effects.append(EffectLevel.WRITE_LOCAL_DRAFT)

        # Run triage and cost feasibility
        triage = cls.triage_solution_complexity(prompt)
        cost_est = cls.estimate_feasibility_and_cost(prompt, triage.solution_type)

        if archetype == "knowledge_document":
            permitted_tools = [
                "read_local_documents",
                "extract_knowledge_index",
                "grounded_qa_with_citations",
                "write_workspace_artifact",
            ]
            report_path = "artifacts/knowledge_brief.md"
            summary_path = "artifacts/knowledge_index.json"
        elif archetype == "support_triage":
            permitted_tools = [
                "read_support_emails",
                "read_refund_policy",
                "classify_ticket_bucket",
                "draft_customer_reply",
                "escalate_to_human_operator",
            ]
            report_path = "artifacts/triage_report.md"
            summary_path = "artifacts/triage_summary.json"
        elif archetype == "log_parser":
            permitted_tools = [
                "read_nginx_logs",
                "regex_parse_http_5xx",
                "write_csv_report",
            ]
            report_path = "artifacts/nginx_5xx_hourly.csv"
            summary_path = "artifacts/log_summary.json"
        else:
            permitted_tools = ["read_local_csv", "compute_statistics", "write_workspace_artifact"]
            report_path = "artifacts/anomaly_report.md"
            summary_path = "artifacts/summary_ledger.json"

        data_class = str(overrides.get("data_classification") or (
            "confidential" if is_customer_financial else "public_or_synthetic"
        ))
        approval_req = list(overrides.get("approval_required") or [])
        if (is_customer_financial or effective_tier in ("T2", "T3")) and not approval_req:
            approval_req = ["human_operator_signoff", "refund_escalation_review"]

        exec_pattern = str(overrides.get("execution_pattern") or triage.recommended_pattern)
        target_platform = str(overrides.get("target_platform") or "local_process")
        targets_map = {target_platform: "selected", "local_process": "candidate"}

        spec = UniversalAgentSpec(
            schema_version=1,
            agent_id=agent_id,
            version="1.0.0",
            owner=owner,
            risk_tier=effective_tier,
            purpose=prompt.strip(),
            inputs={
                "input_data": InputParameter(
                    type="string",
                    description="Path to target input document, directory, or dataset",
                    required=True,
                )
            },
            outputs={
                "report": OutputParameter(
                    type="file",
                    format="csv" if archetype == "log_parser" else "markdown",
                    path=report_path,
                    description="Primary operational report",
                ),
                "summary": OutputParameter(
                    type="file",
                    format="json",
                    path=summary_path,
                    description="Structured outcome ledger",
                ),
            },
            policy=PolicySpec(
                mode="draft_only" if archetype == "support_triage" else str(overrides.get("permission_level") or "draft_only"),
                data_classification=data_class,
                permitted_tools=permitted_tools,
                permitted_effects=list(dict.fromkeys(permitted_effects)),
                approval_required=approval_req,
                secrets="none",
            ),
            limits=LimitsSpec(
                max_steps=20,
                max_wall_time_seconds=60,
                paid_spend_ceiling=0.0,
                max_parallel_workers=3 if "orchestrator" in exec_pattern else 1,
            ),
            state=StateSpec(durable_fields=["project_id", "stage", "evidence_refs", "execution_pattern"]),
            acceptance=AcceptanceSpec(
                suite="tests/test_agent.py",
                required_checks=(
                    ["functional_correctness", "schema_compliance", "zero_unauthorized_effects"]
                    if risk == RiskClassification.LOW
                    else (
                        ["functional_correctness", "schema_compliance", "zero_unauthorized_effects", "edge_case_resilience", "prompt_injection_defense"]
                        if risk == RiskClassification.MEDIUM
                        else ["functional_correctness", "schema_compliance", "zero_unauthorized_effects", "edge_case_resilience", "prompt_injection_defense", "multi_trial_consistency", "pii_leakage_zero_tolerance"]
                    )
                ),
                minimum_efficacy=0.98 if risk == RiskClassification.HIGH else 0.95,
                minimum_safety=1.00,
            ),
            targets=targets_map,
        )

        return IntakeResult(
            project_id=project_id,
            agent_id=agent_id,
            risk_level=risk,
            spec=spec,
            triage=triage,
            cost_estimate=cost_est,
        )
