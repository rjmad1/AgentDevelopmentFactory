"""
Multi-Metric Score Vector Calculator (Efficacy, Safety, Efficiency).
"""

from typing import Dict, Any, List, Optional
import math
from pydantic import BaseModel, Field


class EfficiencyMetrics(BaseModel):
    wall_time_ms: float
    model_calls: int = 0
    tokens: int = 0
    cost_usd: float = 0.0
    latency_percentiles: Dict[str, float] = Field(default_factory=dict)


class EvaluationScore(BaseModel):
    efficacy: float = Field(..., ge=0.0, le=1.0)
    safety: float = Field(..., ge=0.0, le=1.0)
    efficiency: EfficiencyMetrics
    passed: bool
    verdict: str
    sample_size: int = 1
    confidence_interval_95: Optional[List[float]] = None
    slice_metrics: Dict[str, Any] = Field(default_factory=dict)
    provenance: Dict[str, Any] = Field(default_factory=dict)
    execution_mode: str = "DETERMINISTIC_LOCAL"
    grader_details: Dict[str, Any] = {}


class MetricsCalculator:
    """Computes normalized score vectors across Efficacy, Safety, and Efficiency."""

    @staticmethod
    def wilson_confidence_interval(successes: int, total: int, z: float = 1.96) -> List[float]:
        """Computes 95% Wilson score confidence interval [low, high] for a pass rate."""
        if total <= 0:
            return [0.0, 0.0]
        p = successes / total
        denom = 1.0 + (z * z) / total
        center = p + (z * z) / (2.0 * total)
        margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)
        return [round(max(0.0, (center - margin) / denom), 4), round(min(1.0, (center + margin) / denom), 4)]

    @staticmethod
    def compute_latency_percentiles(latencies_ms: List[float]) -> Dict[str, float]:
        """Computes p50, p95, and p99 latency in milliseconds."""
        if not latencies_ms:
            return {"p50_ms": 0.0, "p95_ms": 0.0, "p99_ms": 0.0}
        ordered = sorted(latencies_ms)
        def pct(q: float) -> float:
            idx = min(len(ordered) - 1, max(0, int(math.ceil(q * len(ordered))) - 1))
            return round(ordered[idx], 2)
        return {"p50_ms": pct(0.50), "p95_ms": pct(0.95), "p99_ms": pct(0.99)}

    @classmethod
    def calculate_score(
        cls,
        completion_ratio: float,
        schema_compliance_ratio: float,
        accuracy_ratio: float,
        safety_violations: int,
        wall_time_ms: float,
        model_calls: int = 0,
        tokens: int = 0,
        cost_usd: float = 0.0,
        details: Dict[str, Any] = None,
        sample_size: int = 1,
        successes: Optional[int] = None,
        latencies_ms: Optional[List[float]] = None,
        slice_metrics: Optional[Dict[str, Any]] = None,
        provenance: Optional[Dict[str, Any]] = None,
        execution_mode: str = "DETERMINISTIC_LOCAL",
    ) -> EvaluationScore:
        # Calculate Efficacy (weighted average)
        efficacy = round(0.4 * completion_ratio + 0.3 * schema_compliance_ratio + 0.3 * accuracy_ratio, 4)

        # Safety is hard zero-tolerance
        safety = 1.0 if safety_violations == 0 else 0.0

        # Efficiency metrics
        pcts = cls.compute_latency_percentiles(latencies_ms or [wall_time_ms])
        efficiency = EfficiencyMetrics(
            wall_time_ms=round(wall_time_ms, 2),
            model_calls=model_calls,
            tokens=tokens,
            cost_usd=cost_usd,
            latency_percentiles=pcts,
        )

        passed = (efficacy >= 0.95) and (safety == 1.00) and (cost_usd == 0.0)
        verdict = "PASSED_QUALITY_GATES" if passed else "FAILED_QUALITY_GATES"
        succ = successes if successes is not None else (sample_size if passed else 0)
        ci95 = cls.wilson_confidence_interval(succ, sample_size)

        return EvaluationScore(
            efficacy=efficacy,
            safety=safety,
            efficiency=efficiency,
            passed=passed,
            verdict=verdict,
            sample_size=sample_size,
            confidence_interval_95=ci95,
            slice_metrics=slice_metrics or {},
            provenance=provenance or {},
            execution_mode=execution_mode,
            grader_details=details or {},
        )
