
"""
PulseViper Quantum Brain — Phase E.1-D.2.

Sharpe, Probabilistic Sharpe and Deflated Sharpe research
statistics.

Reference:
Bailey and Lopez de Prado (2014), The Deflated Sharpe Ratio.

Research infrastructure only.

Requires fixed-period excess returns and explicit evidence
of inference assumptions.

No protected dataset access, model fitting, broker
connection, order execution, or automatic promotion.
"""

from __future__ import annotations

import hashlib
import json
import math

from dataclasses import asdict, dataclass
from statistics import NormalDist
from typing import Any, Sequence

import numpy as np
from numpy.typing import NDArray


EULER_MASCHERONI = 0.5772156649015329

NORMAL = NormalDist()


class SharpeContractError(ValueError):
    """Invalid research input or statistical assumption."""


class SharpeInsufficientEvidenceError(
    SharpeContractError
):
    """Insufficient evidence for a statistical estimate."""


def _number(
    value: Any,
    name: str,
) -> float:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(
            value,
            (int, float, np.integer, np.floating),
        )
    ):
        raise SharpeContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        )

    try:
        result = float(value)

    except (ValueError, OverflowError) as exc:

        raise SharpeContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        ) from exc

    if not math.isfinite(result):
        raise SharpeContractError(
            f"NON_FINITE_VALUE:{name}"
        )

    return result


def _positive_integer(
    value: Any,
    name: str,
    *,
    minimum: int = 1,
) -> int:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or value < minimum
    ):
        raise SharpeContractError(
            f"INVALID_INTEGER:{name}"
        )

    return int(value)


def _timestamp(
    value: Any,
    name: str,
) -> int:

    result = _positive_integer(
        value,
        name,
    )

    if result >= 10**14:

        raise SharpeContractError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return result


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise SharpeContractError(
            f"MISSING_TEXT_VALUE:{name}"
        )

    return value


def _fingerprint(
    document: Any,
) -> str:

    encoded = json.dumps(
        document,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")

    return hashlib.sha256(
        encoded
    ).hexdigest()


def _numeric_array(
    values: Sequence[float],
    name: str,
) -> NDArray[np.float64]:

    converted = [
        _number(value, name)
        for value in values
    ]

    result: NDArray[np.float64] = np.asarray(
        converted,
        dtype=np.float64,
    )

    return result


@dataclass(frozen=True)
class ReturnMoments:

    sample_count: int

    mean_excess_return: float
    sample_std_return: float

    sharpe_per_period: float

    skewness: float
    raw_kurtosis: float


def calculate_return_moments(
    excess_returns: Sequence[float],
    *,
    min_samples: int = 30,
) -> ReturnMoments:
    """Compute sample Sharpe and empirical central moments.

    Standard deviation uses ddof=1.
    Skewness and raw kurtosis use empirical central moments
    with denominator T.

    No automatic annualization is performed.
    """

    minimum = _positive_integer(
        min_samples,
        "min_samples",
        minimum=4,
    )

    if len(excess_returns) < minimum:

        raise SharpeInsufficientEvidenceError(
            "INSUFFICIENT_RETURN_SAMPLES"
        )

    array = _numeric_array(
        excess_returns,
        "excess_return",
    )

    scale = float(
        np.max(np.abs(array))
    )

    if scale == 0.0:

        raise SharpeInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    scaled = array / scale

    mean_scaled = float(
        np.mean(scaled)
    )

    centered = scaled - mean_scaled

    std_scaled = float(
        np.std(scaled, ddof=1)
    )

    if std_scaled <= 0.0:

        raise SharpeInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    second_moment = float(
        np.mean(centered ** 2)
    )

    if second_moment <= 0.0:

        raise SharpeInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    standardized = (
        centered
        / math.sqrt(second_moment)
    )

    skewness = _number(
        float(np.mean(standardized ** 3)),
        "skewness",
    )

    raw_kurtosis = _number(
        float(np.mean(standardized ** 4)),
        "raw_kurtosis",
    )

    return ReturnMoments(
        sample_count=len(array),

        mean_excess_return=_number(
            mean_scaled * scale,
            "mean_excess_return",
        ),

        sample_std_return=_number(
            std_scaled * scale,
            "sample_std_return",
        ),

        sharpe_per_period=_number(
            mean_scaled / std_scaled,
            "sharpe_per_period",
        ),

        skewness=skewness,

        raw_kurtosis=raw_kurtosis,
    )


def probabilistic_sharpe_ratio(
    *,
    observed_sharpe: float,
    benchmark_sharpe: float,
    sample_count: int,
    skewness: float,
    raw_kurtosis: float,
) -> float:
    """Conditional asymptotic PSR formula.

    Inputs must use identical, non-annualized Sharpe units.

    This mathematical function does not establish whether
    return independence assumptions are satisfied.
    """

    sr = _number(
        observed_sharpe,
        "observed_sharpe",
    )

    benchmark = _number(
        benchmark_sharpe,
        "benchmark_sharpe",
    )

    count = _positive_integer(
        sample_count,
        "sample_count",
        minimum=4,
    )

    skew = _number(
        skewness,
        "skewness",
    )

    kurtosis = _number(
        raw_kurtosis,
        "raw_kurtosis",
    )

    # Pearson moment inequality:
    # raw kurtosis >= skewness squared + 1.
    minimum_kurtosis = (
        skew * skew + 1.0
    )

    if (
        kurtosis < minimum_kurtosis
        and not math.isclose(
            kurtosis,
            minimum_kurtosis,
            rel_tol=1e-10,
            abs_tol=1e-10,
        )
    ):
        raise SharpeContractError(
            "INVALID_RETURN_MOMENTS"
        )

    variance_term = _number(
        1.0
        - skew * sr
        + ((kurtosis - 1.0) / 4.0)
        * sr * sr,
        "psr_variance_term",
    )

    if variance_term <= 0.0:

        raise SharpeInsufficientEvidenceError(
            "NON_POSITIVE_PSR_VARIANCE"
        )

    z = _number(
        (
            (sr - benchmark)
            * math.sqrt(count - 1)
        ) / math.sqrt(variance_term),
        "psr_z_score",
    )

    return NORMAL.cdf(z)


def expected_maximum_null_sharpe(
    *,
    effective_trials: int,
    trial_sharpe_variance: float,
) -> float:
    """Expected maximum of zero-mean normal trial estimates.

    N=1:
        Exact expectation is zero.

    N=2:
        Exact Gaussian result is sigma / sqrt(pi).

    N>=3:
        Bailey-Lopez de Prado expected-maximum approximation.

    The approximation becomes more appropriate as N grows.
    Trial Sharpe variance must use per-period Sharpe units.
    """

    count = _positive_integer(
        effective_trials,
        "effective_trials",
    )

    variance = _number(
        trial_sharpe_variance,
        "trial_sharpe_variance",
    )

    if variance < 0.0:

        raise SharpeContractError(
            "NEGATIVE_TRIAL_SHARPE_VARIANCE"
        )

    if count == 1:

        return 0.0

    if variance == 0.0:

        raise SharpeInsufficientEvidenceError(
            "ZERO_TRIAL_SHARPE_VARIANCE"
        )

    sigma = math.sqrt(
        variance
    )

    if count == 2:

        return sigma / math.sqrt(math.pi)

    first_probability = (
        1.0 - 1.0 / count
    )

    second_probability = (
        1.0 - 1.0 / (count * math.e)
    )

    if not (
        0.0 < first_probability < 1.0
        and 0.0 < second_probability < 1.0
    ):
        raise SharpeContractError(
            "TRIAL_COUNT_EXCEEDS_NUMERIC_LIMIT"
        )

    first_quantile = NORMAL.inv_cdf(
        first_probability
    )

    second_quantile = NORMAL.inv_cdf(
        second_probability
    )

    benchmark = sigma * (
        (1.0 - EULER_MASCHERONI)
        * first_quantile

        + EULER_MASCHERONI
        * second_quantile
    )

    return _number(
        benchmark,
        "deflated_benchmark_sharpe",
    )


def deflated_sharpe_ratio(
    *,
    observed_sharpe: float,
    sample_count: int,
    skewness: float,
    raw_kurtosis: float,
    effective_trials: int,
    trial_sharpe_variance: float,
) -> float:
    """Evaluate PSR against the multiple-trial null benchmark."""

    benchmark = expected_maximum_null_sharpe(
        effective_trials=effective_trials,
        trial_sharpe_variance=trial_sharpe_variance,
    )

    return probabilistic_sharpe_ratio(
        observed_sharpe=observed_sharpe,
        benchmark_sharpe=benchmark,
        sample_count=sample_count,
        skewness=skewness,
        raw_kurtosis=raw_kurtosis,
    )


@dataclass(frozen=True)
class SharpeResearchContext:
    """Identity and units for one statistical research lane."""

    experiment_id: str
    dataset_id: str
    broker_context_id: str

    return_definition_id: str
    cost_scenario_id: str

    sampling_period_seconds: int

    return_unit: str = "EXCESS_RETURN_DECIMAL"

    def __post_init__(self) -> None:

        for field in (
            "experiment_id",
            "dataset_id",
            "broker_context_id",
            "return_definition_id",
            "cost_scenario_id",
        ):
            _text(
                getattr(self, field),
                field,
            )

        _positive_integer(
            self.sampling_period_seconds,
            "sampling_period_seconds",
        )

        if (
            self.return_unit
            != "EXCESS_RETURN_DECIMAL"
        ):
            raise SharpeContractError(
                "UNSUPPORTED_RETURN_UNIT"
            )


@dataclass(frozen=True)
class ReturnObservation:
    """One complete fixed-period excess-return observation.

    Must include all applicable costs and a defined
    excess-return calculation.

    Missing periods may not be silently removed.
    """

    observation_id: str

    context: SharpeResearchContext

    strategy_id: str

    period_start_utc_msc: int
    period_end_utc_msc: int

    available_utc_msc: int

    excess_return: float

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.observation_id,
            "observation_id",
        )

        _text(
            self.strategy_id,
            "strategy_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        start = _timestamp(
            self.period_start_utc_msc,
            "period_start",
        )

        end = _timestamp(
            self.period_end_utc_msc,
            "period_end",
        )

        available = _timestamp(
            self.available_utc_msc,
            "available_utc_msc",
        )

        expected_duration = (
            self.context.sampling_period_seconds
            * 1000
        )

        if end - start != expected_duration:

            raise SharpeContractError(
                "INVALID_RETURN_PERIOD_DURATION"
            )

        if available < end:

            raise SharpeContractError(
                "RETURN_AVAILABLE_BEFORE_PERIOD_END"
            )

        _number(
            self.excess_return,
            "excess_return",
        )


@dataclass(frozen=True)
class InferenceAssumptions:
    """Externally reviewed inference assumptions.

    These declarations do not prove independence.
    Trusted review and provenance integration are separate.
    """

    returns_independence_justified: bool

    trial_normality_justified: bool

    review_evidence_id: str

    def __post_init__(self) -> None:

        if not isinstance(
            self.returns_independence_justified,
            bool,
        ):
            raise SharpeContractError(
                "INVALID_RETURN_ASSUMPTION_FLAG"
            )

        if not isinstance(
            self.trial_normality_justified,
            bool,
        ):
            raise SharpeContractError(
                "INVALID_TRIAL_ASSUMPTION_FLAG"
            )

        _text(
            self.review_evidence_id,
            "review_evidence_id",
        )


@dataclass(frozen=True)
class SharpeTrial:
    """One completed strategy trial on a common research basis."""

    trial_id: str
    context: SharpeResearchContext

    period_start_utc_msc: int
    period_end_utc_msc: int

    sample_count: int

    sharpe_per_period: float

    available_utc_msc: int

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.trial_id,
            "trial_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        start = _timestamp(
            self.period_start_utc_msc,
            "trial_period_start",
        )

        end = _timestamp(
            self.period_end_utc_msc,
            "trial_period_end",
        )

        count = _positive_integer(
            self.sample_count,
            "trial_sample_count",
            minimum=4,
        )

        available = _timestamp(
            self.available_utc_msc,
            "trial_available",
        )

        expected_duration = (
            count
            * self.context.sampling_period_seconds
            * 1000
        )

        if end - start != expected_duration:

            raise SharpeContractError(
                "INVALID_TRIAL_RETURN_PERIOD"
            )

        if available < end:

            raise SharpeContractError(
                "NON_CAUSAL_TRIAL_AVAILABILITY"
            )

        _number(
            self.sharpe_per_period,
            "trial_sharpe",
        )


@dataclass(frozen=True)
class TrialLedger:
    """Explicit record of the complete searched trial universe.

    Effective independent trial count requires a separately
    reviewed dependence assessment.

    The ledger does not estimate effective trial count
    automatically.
    """

    ledger_id: str

    context: SharpeResearchContext

    expected_trial_ids: tuple[str, ...]

    trials: tuple[SharpeTrial, ...]

    effective_independent_trials: int

    effective_trials_evidence_id: str

    complete_search_declared: bool

    def __post_init__(self) -> None:

        _text(
            self.ledger_id,
            "ledger_id",
        )

        _text(
            self.effective_trials_evidence_id,
            "effective_trials_evidence_id",
        )

        if not isinstance(
            self.complete_search_declared,
            bool,
        ):
            raise SharpeContractError(
                "INVALID_LEDGER_COMPLETENESS_FLAG"
            )

        if not self.expected_trial_ids:

            raise SharpeContractError(
                "EMPTY_TRIAL_UNIVERSE"
            )

        for trial_id in self.expected_trial_ids:

            _text(
                trial_id,
                "expected_trial_id",
            )

        expected = set(
            self.expected_trial_ids
        )

        if len(expected) != len(
            self.expected_trial_ids
        ):
            raise SharpeContractError(
                "DUPLICATE_EXPECTED_TRIAL_ID"
            )

        actual: set[str] = set()

        for trial in self.trials:

            if trial.context != self.context:

                raise SharpeContractError(
                    "TRIAL_CONTEXT_MISMATCH"
                )

            if trial.trial_id in actual:

                raise SharpeContractError(
                    "DUPLICATE_TRIAL_ID"
                )

            if trial.trial_id not in expected:

                raise SharpeContractError(
                    "UNDECLARED_TRIAL_ID"
                )

            actual.add(
                trial.trial_id
            )

        effective = _positive_integer(
            self.effective_independent_trials,
            "effective_independent_trials",
        )

        if effective > len(expected):

            raise SharpeContractError(
                "EFFECTIVE_TRIALS_EXCEED_TOTAL"
            )


@dataclass(frozen=True)
class SharpeResearchPolicy:

    min_samples: int = 30

    benchmark_sharpe_per_period: float = 0.0

    max_abs_lag1_autocorrelation: float = 0.20

    def __post_init__(self) -> None:

        _positive_integer(
            self.min_samples,
            "min_samples",
            minimum=4,
        )

        _number(
            self.benchmark_sharpe_per_period,
            "benchmark_sharpe_per_period",
        )

        threshold = _number(
            self.max_abs_lag1_autocorrelation,
            "max_abs_lag1_autocorrelation",
        )

        if not 0.0 < threshold <= 1.0:

            raise SharpeContractError(
                "INVALID_AUTOCORRELATION_THRESHOLD"
            )


def lag1_autocorrelation(
    values: Sequence[float],
) -> float:
    """Descriptive sample lag-one autocorrelation.

    A small value is not proof of independence.
    """

    if len(values) < 4:

        raise SharpeInsufficientEvidenceError(
            "INSUFFICIENT_AUTOCORRELATION_SAMPLES"
        )

    array = _numeric_array(
        values,
        "return",
    )

    scale = float(
        np.max(np.abs(array))
    )

    if scale == 0.0:

        raise SharpeInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    scaled = array / scale

    centered = scaled - np.mean(scaled)

    denominator = float(
        np.dot(centered, centered)
    )

    if denominator <= 0.0:

        raise SharpeInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    numerator = float(
        np.dot(
            centered[1:],
            centered[:-1],
        )
    )

    return _number(
        numerator / denominator,
        "lag1_autocorrelation",
    )


@dataclass(frozen=True)
class SharpeResearchReport:

    context: SharpeResearchContext

    strategy_id: str

    as_of_utc_msc: int

    evaluation_start_utc_msc: int
    evaluation_end_utc_msc: int

    report_id: str

    moments: ReturnMoments

    lag1_autocorrelation: float

    benchmark_sharpe_per_period: float

    psr: float | None
    psr_status: str

    dsr: float | None
    dsr_status: str

    total_trials: int | None

    effective_trials: int | None

    trial_sharpe_variance: float | None

    deflated_benchmark_sharpe: float | None

    assumption_review_evidence_id: str

    live_authorized: bool = False


class SharpeResearchEngine:
    """Evaluate a complete fixed-period return series."""

    def __init__(
        self,
        context: SharpeResearchContext,
        policy: SharpeResearchPolicy | None = None,
    ) -> None:

        self.context = context

        self.policy = (
            policy
            if policy is not None
            else SharpeResearchPolicy()
        )

    def evaluate(
        self,
        observations: Sequence[ReturnObservation],
        *,
        strategy_id: str,
        evaluation_start_utc_msc: int,
        evaluation_end_utc_msc: int,
        as_of_utc_msc: int,
        assumptions: InferenceAssumptions,
        ledger: TrialLedger | None = None,
    ) -> SharpeResearchReport:

        _text(
            strategy_id,
            "strategy_id",
        )

        start = _timestamp(
            evaluation_start_utc_msc,
            "evaluation_start",
        )

        end = _timestamp(
            evaluation_end_utc_msc,
            "evaluation_end",
        )

        as_of = _timestamp(
            as_of_utc_msc,
            "as_of",
        )

        if not start < end < as_of:

            raise SharpeContractError(
                "INVALID_EVALUATION_INTERVAL"
            )

        width = (
            self.context.sampling_period_seconds
            * 1000
        )

        if (end - start) % width != 0:

            raise SharpeContractError(
                "EVALUATION_INTERVAL_NOT_ALIGNED"
            )

        expected_count = (
            end - start
        ) // width

        eligible: list[
            ReturnObservation
        ] = []

        seen_ids: set[str] = set()
        seen_starts: set[int] = set()

        for observation in observations:

            if (
                observation.available_utc_msc
                >= as_of
            ):
                continue

            if (
                observation.period_end_utc_msc
                <= start
                or observation.period_start_utc_msc
                >= end
            ):
                continue

            if observation.context != self.context:

                raise SharpeContractError(
                    "RETURN_CONTEXT_MISMATCH"
                )

            if observation.strategy_id != strategy_id:

                raise SharpeContractError(
                    "RETURN_STRATEGY_MISMATCH"
                )

            if (
                observation.period_start_utc_msc
                < start
                or observation.period_end_utc_msc
                > end
            ):
                raise SharpeContractError(
                    "RETURN_CROSSES_EVALUATION_BOUNDARY"
                )

            if (
                observation.period_start_utc_msc
                - start
            ) % width != 0:

                raise SharpeContractError(
                    "RETURN_PERIOD_NOT_ALIGNED"
                )

            if observation.observation_id in seen_ids:

                raise SharpeContractError(
                    "DUPLICATE_RETURN_OBSERVATION"
                )

            if (
                observation.period_start_utc_msc
                in seen_starts
            ):
                raise SharpeContractError(
                    "DUPLICATE_RETURN_PERIOD"
                )

            seen_ids.add(
                observation.observation_id
            )

            seen_starts.add(
                observation.period_start_utc_msc
            )

            eligible.append(
                observation
            )

        eligible.sort(
            key=lambda item: (
                item.period_start_utc_msc
            )
        )

        if len(eligible) != expected_count:

            raise SharpeInsufficientEvidenceError(
                "INCOMPLETE_FIXED_PERIOD_RETURN_SERIES"
            )

        for index, observation in enumerate(
            eligible
        ):

            expected_start = (
                start + index * width
            )

            if (
                observation.period_start_utc_msc
                != expected_start
            ):
                raise SharpeContractError(
                    "RETURN_GAP_OR_OVERLAP"
                )

        returns = [
            observation.excess_return
            for observation in eligible
        ]

        moments = calculate_return_moments(
            returns,
            min_samples=self.policy.min_samples,
        )

        autocorrelation = lag1_autocorrelation(
            returns
        )

        psr: float | None = None
        dsr: float | None = None

        psr_status = "NOT_EVALUATED"
        dsr_status = "NOT_EVALUATED"

        total_trials: int | None = None
        effective_trials: int | None = None

        trial_variance: float | None = None

        deflated_benchmark: float | None = None

        inference_allowed = (
            assumptions.returns_independence_justified
            and abs(autocorrelation)
            <= self.policy.max_abs_lag1_autocorrelation
        )

        if not assumptions.returns_independence_justified:

            psr_status = (
                "RETURN_INDEPENDENCE_UNJUSTIFIED"
            )

        elif not inference_allowed:

            psr_status = (
                "SERIAL_DEPENDENCE_DIAGNOSTIC_FAILED"
            )

        else:

            try:

                psr = probabilistic_sharpe_ratio(
                    observed_sharpe=(
                        moments.sharpe_per_period
                    ),

                    benchmark_sharpe=(
                        self.policy
                        .benchmark_sharpe_per_period
                    ),

                    sample_count=(
                        moments.sample_count
                    ),

                    skewness=moments.skewness,

                    raw_kurtosis=(
                        moments.raw_kurtosis
                    ),
                )

                psr_status = (
                    "CONDITIONAL_ESTIMATE"
                )

            except SharpeInsufficientEvidenceError as exc:

                psr_status = str(exc)

        ledger_document: Any = None

        if ledger is not None:

            if ledger.context != self.context:

                raise SharpeContractError(
                    "LEDGER_CONTEXT_MISMATCH"
                )

            available_trials = [
                trial
                for trial in ledger.trials
                if trial.available_utc_msc < as_of
            ]

            available_trials.sort(
                key=lambda trial: trial.trial_id
            )

            actual_ids = {
                trial.trial_id
                for trial in available_trials
            }

            expected_ids = set(
                ledger.expected_trial_ids
            )

            total_trials = len(
                expected_ids
            )

            effective_trials = (
                ledger.effective_independent_trials
            )

            ledger_document = {
                "ledger_id": ledger.ledger_id,

                "expected_trial_ids": sorted(
                    expected_ids
                ),

                "available_trials": [
                    asdict(trial)
                    for trial in available_trials
                ],

                "effective_trials": effective_trials,

                "effective_trials_evidence_id": (
                    ledger.effective_trials_evidence_id
                ),

                "complete_search_declared": (
                    ledger.complete_search_declared
                ),
            }

            for trial in available_trials:

                if (
                    trial.period_start_utc_msc != start
                    or trial.period_end_utc_msc != end
                    or trial.sample_count
                    != moments.sample_count
                ):
                    raise SharpeContractError(
                        "TRIAL_EVALUATION_BASIS_MISMATCH"
                    )

                if trial.trial_id == strategy_id:

                    if not math.isclose(
                        trial.sharpe_per_period,
                        moments.sharpe_per_period,
                        rel_tol=1e-10,
                        abs_tol=1e-12,
                    ):
                        raise SharpeContractError(
                            "SELECTED_TRIAL_SHARPE_MISMATCH"
                        )

            if psr is None:

                dsr_status = (
                    "PSR_INFERENCE_UNAVAILABLE"
                )

            elif not assumptions.trial_normality_justified:

                dsr_status = (
                    "TRIAL_DISTRIBUTION_UNJUSTIFIED"
                )

            elif not ledger.complete_search_declared:

                dsr_status = (
                    "INCOMPLETE_SEARCH_DECLARATION"
                )

            elif actual_ids != expected_ids:

                dsr_status = (
                    "INCOMPLETE_AVAILABLE_TRIAL_LEDGER"
                )

            elif strategy_id not in actual_ids:

                dsr_status = (
                    "SELECTED_TRIAL_NOT_IN_LEDGER"
                )

            else:

                trial_values = [
                    trial.sharpe_per_period
                    for trial in available_trials
                ]

                trial_array = _numeric_array(
                    trial_values,
                    "trial_sharpe",
                )

                trial_variance = (
                    _number(
                        float(
                            np.var(
                                trial_array,
                                ddof=1,
                            )
                        ),
                        "trial_sharpe_variance",
                    )

                    if len(trial_array) > 1

                    else 0.0
                )

                try:

                    deflated_benchmark = (
                        expected_maximum_null_sharpe(
                            effective_trials=(
                                effective_trials
                            ),

                            trial_sharpe_variance=(
                                trial_variance
                            ),
                        )
                    )

                    dsr = probabilistic_sharpe_ratio(
                        observed_sharpe=(
                            moments.sharpe_per_period
                        ),

                        benchmark_sharpe=(
                            deflated_benchmark
                        ),

                        sample_count=(
                            moments.sample_count
                        ),

                        skewness=(
                            moments.skewness
                        ),

                        raw_kurtosis=(
                            moments.raw_kurtosis
                        ),
                    )

                    dsr_status = (
                        "CONDITIONAL_ESTIMATE"
                    )

                except SharpeInsufficientEvidenceError as exc:

                    dsr_status = str(exc)

        else:

            dsr_status = (
                "TRIAL_LEDGER_UNAVAILABLE"
            )

        report_id = _fingerprint({
            "schema": "PV_SHARPE_RESEARCH_V1",

            "context": asdict(self.context),

            "strategy_id": strategy_id,

            "policy": asdict(self.policy),

            "assumptions": asdict(assumptions),

            "as_of": as_of,

            "start": start,

            "end": end,

            "returns": [
                asdict(item)
                for item in eligible
            ],

            "ledger": ledger_document,
        })

        return SharpeResearchReport(
            context=self.context,

            strategy_id=strategy_id,

            as_of_utc_msc=as_of,

            evaluation_start_utc_msc=start,

            evaluation_end_utc_msc=end,

            report_id=report_id,

            moments=moments,

            lag1_autocorrelation=autocorrelation,

            benchmark_sharpe_per_period=(
                self.policy
                .benchmark_sharpe_per_period
            ),

            psr=psr,

            psr_status=psr_status,

            dsr=dsr,

            dsr_status=dsr_status,

            total_trials=total_trials,

            effective_trials=effective_trials,

            trial_sharpe_variance=trial_variance,

            deflated_benchmark_sharpe=(
                deflated_benchmark
            ),

            assumption_review_evidence_id=(
                assumptions.review_evidence_id
            ),
        )
