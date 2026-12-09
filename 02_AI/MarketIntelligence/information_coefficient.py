
"""
PulseViper Quantum Brain — Phase E.1-D.1.

Time-series Information Coefficient research infrastructure.

Supports:
    Pearson IC
    Spearman Rank IC
    Chronological window IC
    IC Information Ratio (ICIR)
    Outcome coverage
    Deterministic non-overlapping observation selection

No model fitting, protected dataset access, live execution,
or automatic research acceptance.
"""

from __future__ import annotations

import math

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np
from numpy.typing import NDArray


SUPPORTED_HORIZONS = (60, 300, 900)


class ICContractError(ValueError):
    """Invalid information coefficient input."""


class ICInsufficientEvidenceError(ICContractError):
    """Insufficient evidence for a defined statistic."""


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
        raise ICContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        )

    result = float(value)

    if not math.isfinite(result):
        raise ICContractError(
            f"NON_FINITE_VALUE:{name}"
        )

    return result


def _timestamp(
    value: Any,
    name: str,
) -> int:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or value <= 0
        or value >= 10**14
    ):
        raise ICContractError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return int(value)


def _positive_integer(
    value: Any,
    name: str,
    minimum: int = 1,
) -> int:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or value < minimum
    ):
        raise ICContractError(
            f"INVALID_INTEGER:{name}"
        )

    return int(value)


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise ICContractError(
            f"MISSING_TEXT_VALUE:{name}"
        )

    return value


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


def pearson_ic(
    scores: Sequence[float],
    outcomes: Sequence[float],
    *,
    min_samples: int = 3,
) -> float:
    """Calculate Pearson correlation without significance claims."""

    minimum = _positive_integer(
        min_samples,
        "min_samples",
        minimum=3,
    )

    if len(scores) != len(outcomes):
        raise ICContractError(
            "UNEQUAL_SAMPLE_LENGTHS"
        )

    if len(scores) < minimum:
        raise ICInsufficientEvidenceError(
            "INSUFFICIENT_IC_SAMPLES"
        )

    x = _numeric_array(scores, "score")
    y = _numeric_array(outcomes, "outcome")

    # Scale first to reduce overflow risk.
    x_scale = float(np.max(np.abs(x)))
    y_scale = float(np.max(np.abs(y)))

    if x_scale == 0.0 or y_scale == 0.0:
        raise ICInsufficientEvidenceError(
            "CONSTANT_IC_INPUT"
        )

    x = x / x_scale
    y = y / y_scale

    x_centered = x - np.mean(x)
    y_centered = y - np.mean(y)

    x_norm = float(
        np.linalg.norm(x_centered)
    )

    y_norm = float(
        np.linalg.norm(y_centered)
    )

    if (
        x_norm <= 0.0
        or y_norm <= 0.0
    ):
        raise ICInsufficientEvidenceError(
            "CONSTANT_IC_INPUT"
        )

    result = float(
        np.dot(
            x_centered / x_norm,
            y_centered / y_norm,
        )
    )

    result = _number(
        result,
        "pearson_ic",
    )

    if (
        result < -1.0 - 1e-10
        or result > 1.0 + 1e-10
    ):
        raise ICContractError(
            "INVALID_CORRELATION_RESULT"
        )

    return max(
        -1.0,
        min(1.0, result),
    )


def average_ranks(
    values: Sequence[float],
) -> list[float]:
    """Assign one-based average ranks, including ties."""

    array = _numeric_array(
        values,
        "rank_value",
    )

    order = np.argsort(
        array,
        kind="stable",
    )

    ranks = np.empty(
        len(array),
        dtype=np.float64,
    )

    start = 0

    while start < len(order):

        end = start + 1

        while (
            end < len(order)
            and array[order[end]]
            == array[order[start]]
        ):
            end += 1

        average_rank = (
            start + 1 + end
        ) / 2.0

        ranks[order[start:end]] = (
            average_rank
        )

        start = end

    return [
        float(value)
        for value in ranks
    ]


def rank_ic(
    scores: Sequence[float],
    outcomes: Sequence[float],
    *,
    min_samples: int = 3,
) -> float:
    """Calculate Spearman correlation with average tie ranks."""

    if len(scores) != len(outcomes):
        raise ICContractError(
            "UNEQUAL_SAMPLE_LENGTHS"
        )

    return pearson_ic(
        average_ranks(scores),
        average_ranks(outcomes),
        min_samples=min_samples,
    )


@dataclass(frozen=True)
class ICResearchContext:
    """Prevent accidental mixing of different research lanes."""

    experiment_id: str
    dataset_id: str
    model_id: str
    broker_context_id: str

    score_definition_id: str
    outcome_definition_id: str

    horizon_seconds: int

    def __post_init__(self) -> None:

        for field in (
            "experiment_id",
            "dataset_id",
            "model_id",
            "broker_context_id",
            "score_definition_id",
            "outcome_definition_id",
        ):
            _text(
                getattr(self, field),
                field,
            )

        if (
            isinstance(self.horizon_seconds, bool)
            or not isinstance(
                self.horizon_seconds,
                int,
            )
            or self.horizon_seconds
            not in SUPPORTED_HORIZONS
        ):
            raise ICContractError(
                "UNSUPPORTED_HORIZON"
            )


@dataclass(frozen=True)
class ICObservation:
    """One prediction and its associated future outcome.

    score must be produced without access to its outcome.

    outcome may be absent when the research outcome
    has not matured or market evidence is missing.

    label_end_utc_msc identifies when the economic
    outcome interval ended.

    outcome_available_utc_msc identifies when the
    complete outcome became available for evaluation.
    """

    observation_id: str
    context: ICResearchContext

    feature_available_utc_msc: int
    prediction_available_utc_msc: int

    score: float

    entry_utc_msc: int | None = None
    label_end_utc_msc: int | None = None

    outcome_available_utc_msc: int | None = None
    outcome: float | None = None

    status: str = "PENDING"

    def __post_init__(self) -> None:

        _text(
            self.observation_id,
            "observation_id",
        )

        feature = _timestamp(
            self.feature_available_utc_msc,
            "feature_available_utc_msc",
        )

        prediction = _timestamp(
            self.prediction_available_utc_msc,
            "prediction_available_utc_msc",
        )

        if prediction < feature:
            raise ICContractError(
                "PREDICTION_PRECEDES_FEATURE"
            )

        _number(
            self.score,
            "score",
        )

        if self.status not in (
            "PENDING",
            "MISSING_ENTRY",
            "MISSING_EXIT",
            "MATURED",
        ):
            raise ICContractError(
                "UNKNOWN_OBSERVATION_STATUS"
            )

        if self.status != "MATURED":

            if (
                self.outcome is not None
                or self.label_end_utc_msc is not None
            ):
                raise ICContractError(
                    "NON_MATURED_OUTCOME_PRESENT"
                )

            if self.entry_utc_msc is not None:

                entry = _timestamp(
                    self.entry_utc_msc,
                    "entry_utc_msc",
                )

                if entry < prediction:
                    raise ICContractError(
                        "ENTRY_PRECEDES_PREDICTION"
                    )

                if self.status == "MISSING_ENTRY":
                    raise ICContractError(
                        "MISSING_ENTRY_HAS_ENTRY_TIME"
                    )

            if self.status == "PENDING":

                if (
                    self.outcome_available_utc_msc
                    is not None
                ):
                    raise ICContractError(
                        "PENDING_HAS_RESOLUTION_TIME"
                    )

            else:

                if (
                    self.outcome_available_utc_msc
                    is None
                ):
                    raise ICContractError(
                        "MISSING_RESOLUTION_TIME"
                    )

                resolved = _timestamp(
                    self.outcome_available_utc_msc,
                    "outcome_available_utc_msc",
                )

                lower_bound = (
                    self.entry_utc_msc
                    if self.entry_utc_msc is not None
                    else prediction
                )

                if resolved < lower_bound:
                    raise ICContractError(
                        "NON_CAUSAL_RESOLUTION_TIME"
                    )

                if (
                    self.status == "MISSING_EXIT"
                    and self.entry_utc_msc is None
                ):
                    raise ICContractError(
                        "MISSING_EXIT_REQUIRES_ENTRY"
                    )

            return

        if (
            self.entry_utc_msc is None
            or self.label_end_utc_msc is None
            or self.outcome_available_utc_msc is None
            or self.outcome is None
        ):
            raise ICContractError(
                "INCOMPLETE_MATURED_OUTCOME"
            )

        entry = _timestamp(
            self.entry_utc_msc,
            "entry_utc_msc",
        )

        label_end = _timestamp(
            self.label_end_utc_msc,
            "label_end_utc_msc",
        )

        available = _timestamp(
            self.outcome_available_utc_msc,
            "outcome_available_utc_msc",
        )

        if not (
            prediction
            <= entry
            < label_end
            <= available
        ):
            raise ICContractError(
                "NON_CAUSAL_OUTCOME_INTERVAL"
            )

        minimum_end = (
            entry
            + self.context.horizon_seconds * 1000
        )

        if label_end < minimum_end:
            raise ICContractError(
                "OUTCOME_HORIZON_TOO_SHORT"
            )

        _number(
            self.outcome,
            "outcome",
        )


@dataclass(frozen=True)
class ICPolicy:
    """Fixed research window and evidence requirements."""

    min_samples: int = 30

    window_seconds: int = 86400

    min_valid_windows: int = 5

    window_anchor_utc_msc: int = 0

    def __post_init__(self) -> None:

        _positive_integer(
            self.min_samples,
            "min_samples",
            minimum=3,
        )

        _positive_integer(
            self.window_seconds,
            "window_seconds",
        )

        _positive_integer(
            self.min_valid_windows,
            "min_valid_windows",
            minimum=2,
        )

        if (
            isinstance(
                self.window_anchor_utc_msc,
                bool,
            )
            or not isinstance(
                self.window_anchor_utc_msc,
                int,
            )
            or self.window_anchor_utc_msc < 0
            or self.window_anchor_utc_msc >= 10**14
        ):
            raise ICContractError(
                "INVALID_WINDOW_ANCHOR"
            )


@dataclass(frozen=True)
class ICMetricResult:

    sample_count: int

    pearson: float | None
    spearman: float | None

    status: str


@dataclass(frozen=True)
class ICWindowResult:

    window_start_utc_msc: int
    window_end_utc_msc: int

    total_observations: int
    matured_observations: int

    metrics: ICMetricResult


@dataclass(frozen=True)
class ICStabilityResult:

    valid_window_count: int

    mean_ic: float | None
    sample_std_ic: float | None

    icir: float | None
    positive_ic_ratio: float | None

    status: str


@dataclass(frozen=True)
class ICResearchReport:

    context: ICResearchContext

    as_of_utc_msc: int

    total_observations: int
    matured_observations: int

    missing_entry_count: int
    missing_exit_count: int
    pending_count: int

    outcome_coverage: float

    full_sample: ICMetricResult

    non_overlapping_sample: ICMetricResult

    non_overlapping_selected_count: int

    non_overlapping_unresolved_count: int

    windows: tuple[ICWindowResult, ...]

    pearson_stability: ICStabilityResult

    rank_stability: ICStabilityResult

    live_authorized: bool = False


def summarize_ic_series(
    values: Sequence[float],
    *,
    min_windows: int = 5,
) -> ICStabilityResult:
    """Descriptive IC stability, without annualization."""

    minimum = _positive_integer(
        min_windows,
        "min_windows",
        minimum=2,
    )

    array = _numeric_array(
        values,
        "window_ic",
    )

    if np.any(
        np.abs(array) > 1.0
    ):
        raise ICContractError(
            "IC_OUTSIDE_VALID_RANGE"
        )

    count = len(array)

    if count < minimum:

        return ICStabilityResult(
            valid_window_count=count,
            mean_ic=None,
            sample_std_ic=None,
            icir=None,
            positive_ic_ratio=None,
            status="INSUFFICIENT_WINDOWS",
        )

    mean = float(
        np.mean(array)
    )

    std = float(
        np.std(array, ddof=1)
    )

    positive_ratio = float(
        np.mean(array > 0.0)
    )

    if std <= 1e-12:

        return ICStabilityResult(
            valid_window_count=count,
            mean_ic=mean,
            sample_std_ic=std,
            icir=None,
            positive_ic_ratio=positive_ratio,
            status="ZERO_IC_VARIANCE",
        )

    return ICStabilityResult(
        valid_window_count=count,
        mean_ic=mean,
        sample_std_ic=std,
        icir=mean / std,
        positive_ic_ratio=positive_ratio,
        status="OK",
    )


def _compute_metrics(
    observations: Sequence[ICObservation],
    min_samples: int,
) -> ICMetricResult:

    scores: list[float] = []
    outcomes: list[float] = []

    for observation in observations:

        if observation.outcome is None:
            raise ICContractError(
                "METRIC_REQUIRES_MATURED_OUTCOME"
            )

        scores.append(
            observation.score
        )

        outcomes.append(
            observation.outcome
        )

    try:

        pearson = pearson_ic(
            scores,
            outcomes,
            min_samples=min_samples,
        )

        spearman = rank_ic(
            scores,
            outcomes,
            min_samples=min_samples,
        )

    except ICInsufficientEvidenceError as exc:

        return ICMetricResult(
            sample_count=len(scores),
            pearson=None,
            spearman=None,
            status=str(exc),
        )

    return ICMetricResult(
        sample_count=len(scores),
        pearson=pearson,
        spearman=spearman,
        status="OK",
    )


def select_non_overlapping(
    observations: Sequence[ICObservation],
) -> tuple[ICObservation, ...]:
    """Select chronologically without using score or outcome value.

    Selection uses the full observation stream, including
    unresolved predictions. A missing outcome cannot create
    an artificial opportunity to select a nearby prediction.

    Completed intervals use their actual resolution time.
    A pending observation blocks subsequent observations
    conservatively for this diagnostic selection.

    The caller must provide a causally filtered as-of stream.
    """

    selected: list[ICObservation] = []

    blocked_until = -1

    ordered = sorted(
        observations,
        key=lambda item: (
            item.prediction_available_utc_msc,
            item.observation_id,
        ),
    )

    for observation in ordered:

        decision = (
            observation.prediction_available_utc_msc
        )

        if decision <= blocked_until:
            continue

        selected.append(
            observation
        )

        if (
            observation.outcome_available_utc_msc
            is None
        ):
            # Cannot establish a causal end of this
            # prediction's observation interval.
            break

        blocked_until = max(
            decision
            + observation.context.horizon_seconds * 1000,
            observation.outcome_available_utc_msc,
        )

    return tuple(selected)


class InformationCoefficientEngine:
    """Evaluate one fixed research context at one as-of cutoff."""

    def __init__(
        self,
        context: ICResearchContext,
        policy: ICPolicy | None = None,
    ) -> None:

        self.context = context

        self.policy = (
            policy
            if policy is not None
            else ICPolicy()
        )

    def evaluate(
        self,
        observations: Sequence[ICObservation],
        *,
        as_of_utc_msc: int,
    ) -> ICResearchReport:

        as_of = _timestamp(
            as_of_utc_msc,
            "as_of_utc_msc",
        )

        policy = self.policy

        eligible: list[ICObservation] = []

        matured: list[ICObservation] = []

        seen_ids: set[str] = set()

        seen_decisions: set[int] = set()

        status_counts = {
            "PENDING": 0,
            "MISSING_ENTRY": 0,
            "MISSING_EXIT": 0,
            "MATURED": 0,
        }

        for observation in observations:

            if (
                observation.prediction_available_utc_msc
                >= as_of
            ):
                continue

            if observation.context != self.context:
                raise ICContractError(
                    "RESEARCH_CONTEXT_MISMATCH"
                )

            if observation.observation_id in seen_ids:
                raise ICContractError(
                    "DUPLICATE_OBSERVATION_ID"
                )

            decision = (
                observation.prediction_available_utc_msc
            )

            if decision in seen_decisions:
                raise ICContractError(
                    "DUPLICATE_PREDICTION_TIMESTAMP"
                )

            seen_ids.add(
                observation.observation_id
            )

            seen_decisions.add(
                decision
            )

            available = (
                observation.outcome_available_utc_msc
            )

            # Outcomes unavailable at the cutoff must
            # be represented as pending, even if their
            # values exist in the supplied offline record.
            if (
                available is None
                or available >= as_of
            ):

                causal_observation = ICObservation(
                    observation_id=(
                        observation.observation_id
                    ),
                    context=observation.context,
                    feature_available_utc_msc=(
                        observation.feature_available_utc_msc
                    ),
                    prediction_available_utc_msc=decision,
                    score=observation.score,
                    status="PENDING",
                )

            else:
                causal_observation = observation

            eligible.append(
                causal_observation
            )

            status_counts[
                causal_observation.status
            ] += 1

            if (
                causal_observation.status
                == "MATURED"
            ):
                matured.append(
                    causal_observation
                )

        eligible.sort(
            key=lambda item: (
                item.prediction_available_utc_msc,
                item.observation_id,
            )
        )

        matured.sort(
            key=lambda item: (
                item.prediction_available_utc_msc,
                item.observation_id,
            )
        )

        total = len(eligible)

        matured_count = len(matured)

        full_metrics = _compute_metrics(
            matured,
            policy.min_samples,
        )

        selected = select_non_overlapping(
            eligible
        )

        selected_matured = [
            observation
            for observation in selected
            if observation.status == "MATURED"
        ]

        selected_unresolved = (
            len(selected)
            - len(selected_matured)
        )

        non_overlapping_metrics = (
            _compute_metrics(
                selected_matured,
                policy.min_samples,
            )
        )

        window_width = (
            policy.window_seconds * 1000
        )

        anchor = (
            policy.window_anchor_utc_msc
        )

        window_groups: dict[
            int,
            list[ICObservation],
        ] = {}

        for observation in eligible:

            timestamp = (
                observation.prediction_available_utc_msc
            )

            window_start = (
                anchor
                + (
                    (timestamp - anchor)
                    // window_width
                ) * window_width
            )

            if window_start not in window_groups:
                window_groups[window_start] = []

            window_groups[
                window_start
            ].append(
                observation
            )

        windows: list[ICWindowResult] = []

        pearson_values: list[float] = []

        rank_values: list[float] = []

        for start in sorted(window_groups):

            group = window_groups[start]

            end = start + window_width

            group_matured = [
                item
                for item in group
                if item.status == "MATURED"
            ]

            if end > as_of:

                metrics = ICMetricResult(
                    sample_count=len(group_matured),
                    pearson=None,
                    spearman=None,
                    status="WINDOW_NOT_CLOSED",
                )

            elif any(
                item.status == "PENDING"
                for item in group
            ):

                metrics = ICMetricResult(
                    sample_count=len(group_matured),
                    pearson=None,
                    spearman=None,
                    status="WINDOW_OUTCOMES_PENDING",
                )

            else:

                metrics = _compute_metrics(
                    group_matured,
                    policy.min_samples,
                )

            windows.append(
                ICWindowResult(
                    window_start_utc_msc=start,
                    window_end_utc_msc=end,
                    total_observations=len(group),
                    matured_observations=(
                        len(group_matured)
                    ),
                    metrics=metrics,
                )
            )

            if metrics.pearson is not None:

                pearson_values.append(
                    metrics.pearson
                )

            if metrics.spearman is not None:

                rank_values.append(
                    metrics.spearman
                )

        return ICResearchReport(
            context=self.context,

            as_of_utc_msc=as_of,

            total_observations=total,

            matured_observations=matured_count,

            missing_entry_count=(
                status_counts["MISSING_ENTRY"]
            ),

            missing_exit_count=(
                status_counts["MISSING_EXIT"]
            ),

            pending_count=(
                status_counts["PENDING"]
            ),

            outcome_coverage=(
                matured_count / total
                if total
                else 0.0
            ),

            full_sample=full_metrics,

            non_overlapping_sample=(
                non_overlapping_metrics
            ),

            non_overlapping_selected_count=(
                len(selected)
            ),

            non_overlapping_unresolved_count=(
                selected_unresolved
            ),

            windows=tuple(windows),

            pearson_stability=summarize_ic_series(
                pearson_values,
                min_windows=policy.min_valid_windows,
            ),

            rank_stability=summarize_ic_series(
                rank_values,
                min_windows=policy.min_valid_windows,
            ),
        )
