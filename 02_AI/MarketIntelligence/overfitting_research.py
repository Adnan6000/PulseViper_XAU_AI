
"""
PulseViper Quantum Brain — Phase E.1-D.3.

Probability of Backtest Overfitting (PBO) using
Combinatorially Symmetric Cross-Validation (CSCV).

Also provides separate purged chronological split planning.

Research infrastructure only.

Reference:
Bailey, Borwein, Lopez de Prado and Zhu,
The Probability of Backtest Overfitting.

No dataset loading, model fitting, protected partition
access, broker connection, or order execution.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import numpy as np
from numpy.typing import NDArray


class OverfittingContractError(ValueError):
    """Invalid research evidence or validation policy."""


class OverfittingInsufficientEvidenceError(
    OverfittingContractError
):
    """Insufficient evidence for the requested analysis."""


def _text(
    value: Any,
    name: str,
) -> str:

    if (
        not isinstance(value, str)
        or not value.strip()
    ):
        raise OverfittingContractError(
            f"MISSING_TEXT_VALUE:{name}"
        )

    return value


def _integer(
    value: Any,
    name: str,
    *,
    minimum: int = 0,
) -> int:

    if (
        isinstance(value, (bool, np.bool_))
        or not isinstance(value, (int, np.integer))
        or value < minimum
    ):
        raise OverfittingContractError(
            f"INVALID_INTEGER:{name}"
        )

    return int(value)


def _timestamp(
    value: Any,
    name: str,
) -> int:

    result = _integer(
        value,
        name,
        minimum=1,
    )

    if result >= 10**14:
        raise OverfittingContractError(
            f"INVALID_TIMESTAMP:{name}"
        )

    return result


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
        raise OverfittingContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        )

    try:
        result = float(value)

    except (ValueError, OverflowError) as exc:
        raise OverfittingContractError(
            f"INVALID_NUMERIC_VALUE:{name}"
        ) from exc

    if not math.isfinite(result):
        raise OverfittingContractError(
            f"NON_FINITE_VALUE:{name}"
        )

    return result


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

    result: NDArray[np.float64] = np.asarray(
        [
            _number(value, name)
            for value in values
        ],
        dtype=np.float64,
    )

    return result


@dataclass(frozen=True)
class PBOResearchContext:
    """Common economic and temporal basis for all trials."""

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

        _integer(
            self.sampling_period_seconds,
            "sampling_period_seconds",
            minimum=1,
        )

        if (
            self.return_unit
            != "EXCESS_RETURN_DECIMAL"
        ):
            raise OverfittingContractError(
                "UNSUPPORTED_RETURN_UNIT"
            )


@dataclass(frozen=True)
class CandidateReturnSeries:
    """One frozen candidate's common-period return series.

    Each period is represented explicitly by its starting
    timestamp, return value and availability timestamp.

    Returns must be cost-adjusted excess returns.
    """

    candidate_id: str

    context: PBOResearchContext

    period_starts_utc_msc: tuple[int, ...]

    excess_returns: tuple[float, ...]

    available_utc_msc: tuple[int, ...]

    evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.candidate_id,
            "candidate_id",
        )

        _text(
            self.evidence_id,
            "evidence_id",
        )

        count = len(
            self.excess_returns
        )

        if count == 0:
            raise OverfittingInsufficientEvidenceError(
                "EMPTY_CANDIDATE_RETURN_SERIES"
            )

        if not (
            len(self.period_starts_utc_msc)
            == len(self.available_utc_msc)
            == count
        ):
            raise OverfittingContractError(
                "UNEQUAL_CANDIDATE_SERIES_LENGTHS"
            )

        width = (
            self.context.sampling_period_seconds
            * 1000
        )

        previous: int | None = None

        for start, available, value in zip(
            self.period_starts_utc_msc,
            self.available_utc_msc,
            self.excess_returns,
            strict=True,
        ):

            start = _timestamp(
                start,
                "return_period_start",
            )

            available = _timestamp(
                available,
                "return_available",
            )

            _number(
                value,
                "excess_return",
            )

            if available < start + width:
                raise OverfittingContractError(
                    "NON_CAUSAL_RETURN_AVAILABILITY"
                )

            if (
                previous is not None
                and start != previous + width
            ):
                raise OverfittingContractError(
                    "RETURN_GAP_OR_OVERLAP"
                )

            previous = start


@dataclass(frozen=True)
class CandidateUniverse:
    """Declared complete searched strategy universe."""

    universe_id: str

    context: PBOResearchContext

    expected_candidate_ids: tuple[str, ...]

    candidates: tuple[CandidateReturnSeries, ...]

    complete_search_declared: bool

    search_evidence_id: str

    def __post_init__(self) -> None:

        _text(
            self.universe_id,
            "universe_id",
        )

        _text(
            self.search_evidence_id,
            "search_evidence_id",
        )

        if not isinstance(
            self.complete_search_declared,
            bool,
        ):
            raise OverfittingContractError(
                "INVALID_COMPLETENESS_FLAG"
            )

        if len(self.expected_candidate_ids) < 2:
            raise OverfittingInsufficientEvidenceError(
                "INSUFFICIENT_CANDIDATES"
            )

        for candidate_id in self.expected_candidate_ids:

            _text(
                candidate_id,
                "expected_candidate_id",
            )

        expected = set(
            self.expected_candidate_ids
        )

        if len(expected) != len(
            self.expected_candidate_ids
        ):
            raise OverfittingContractError(
                "DUPLICATE_EXPECTED_CANDIDATE"
            )

        actual: set[str] = set()

        for candidate in self.candidates:

            if candidate.context != self.context:
                raise OverfittingContractError(
                    "CANDIDATE_CONTEXT_MISMATCH"
                )

            if candidate.candidate_id in actual:
                raise OverfittingContractError(
                    "DUPLICATE_CANDIDATE_ID"
                )

            if candidate.candidate_id not in expected:
                raise OverfittingContractError(
                    "UNDECLARED_CANDIDATE"
                )

            actual.add(
                candidate.candidate_id
            )


@dataclass(frozen=True)
class CSCVPolicy:
    """Fixed symmetric partition and scoring policy."""

    block_count: int = 8

    min_samples_per_block: int = 30

    max_combinations: int = 20_000

    performance_metric: str = "SHARPE"

    def __post_init__(self) -> None:

        blocks = _integer(
            self.block_count,
            "block_count",
            minimum=4,
        )

        if blocks % 2 != 0:
            raise OverfittingContractError(
                "BLOCK_COUNT_MUST_BE_EVEN"
            )

        if blocks > 20:
            raise OverfittingContractError(
                "BLOCK_COUNT_EXCEEDS_LIMIT"
            )

        _integer(
            self.min_samples_per_block,
            "min_samples_per_block",
            minimum=2,
        )

        maximum = _integer(
            self.max_combinations,
            "max_combinations",
            minimum=1,
        )

        combinations = math.comb(
            blocks,
            blocks // 2,
        )

        if combinations > maximum:
            raise OverfittingContractError(
                "COMBINATION_BUDGET_EXCEEDED"
            )

        if self.performance_metric not in (
            "SHARPE",
            "MEAN_EXCESS_RETURN",
        ):
            raise OverfittingContractError(
                "UNSUPPORTED_PERFORMANCE_METRIC"
            )


def calculate_performance(
    values: Sequence[float],
    metric: str,
) -> float:
    """Higher values must always represent better performance."""

    if len(values) < 2:
        raise OverfittingInsufficientEvidenceError(
            "INSUFFICIENT_PERFORMANCE_SAMPLES"
        )

    array = _numeric_array(
        values,
        "performance_return",
    )

    scale = float(
        np.max(np.abs(array))
    )

    if metric == "MEAN_EXCESS_RETURN":

        if scale == 0.0:
            return 0.0

        return _number(
            float(
                np.mean(array / scale)
            ) * scale,
            "mean_excess_return",
        )

    if metric != "SHARPE":
        raise OverfittingContractError(
            "UNSUPPORTED_PERFORMANCE_METRIC"
        )

    if scale == 0.0:
        raise OverfittingInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    scaled = array / scale

    std = float(
        np.std(scaled, ddof=1)
    )

    if std <= 0.0:
        raise OverfittingInsufficientEvidenceError(
            "ZERO_RETURN_VARIANCE"
        )

    return _number(
        float(np.mean(scaled)) / std,
        "performance_sharpe",
    )


def ascending_average_rank(
    values: Sequence[float],
    selected_index: int,
) -> float:
    """Worst rank is 1; best rank is N.

    Exact ties receive the average of occupied ranks.
    """

    index = _integer(
        selected_index,
        "selected_index",
    )

    if len(values) < 2:
        raise OverfittingInsufficientEvidenceError(
            "INSUFFICIENT_RANK_CANDIDATES"
        )

    if index >= len(values):
        raise OverfittingContractError(
            "SELECTED_INDEX_OUTSIDE_RANGE"
        )

    validated = [
        _number(value, "ranking_score")
        for value in values
    ]

    selected = validated[index]

    lower = sum(
        value < selected
        for value in validated
    )

    equal = sum(
        value == selected
        for value in validated
    )

    return float(
        lower + (equal + 1) / 2.0
    )


def rank_logit(
    rank: float,
    candidate_count: int,
) -> float:

    count = _integer(
        candidate_count,
        "candidate_count",
        minimum=2,
    )

    value = _number(
        rank,
        "rank",
    )

    if not 1.0 <= value <= count:
        raise OverfittingContractError(
            "RANK_OUTSIDE_VALID_RANGE"
        )

    omega = value / (
        count + 1.0
    )

    return math.log(
        omega / (1.0 - omega)
    )


@dataclass(frozen=True)
class CSCVSplitResult:

    in_sample_blocks: tuple[int, ...]

    out_of_sample_blocks: tuple[int, ...]

    selected_candidate_id: str

    selected_is_performance: float

    selected_oos_performance: float

    selected_oos_rank: float

    relative_oos_rank: float

    logit: float

    is_winner_tie_count: int

    overfitting_event: bool

    negative_oos_performance: bool


@dataclass(frozen=True)
class PBOResearchReport:

    context: PBOResearchContext

    universe_id: str

    report_id: str

    as_of_utc_msc: int

    candidate_count: int

    return_period_count: int

    block_count: int

    samples_per_block: int

    combination_count: int

    performance_metric: str

    pbo: float

    strictly_negative_logit_ratio: float

    zero_logit_ratio: float

    negative_oos_performance_ratio: float

    is_winner_tie_ratio: float

    median_logit: float

    splits: tuple[CSCVSplitResult, ...]

    status: str = "DESCRIPTIVE_CSCV_ESTIMATE"

    live_authorized: bool = False


class CSCVOverfittingEngine:
    """Exhaustive CSCV for frozen candidate return streams.

    CSCV is a strategy-selection diagnostic.

    It is not forward-only model training or a substitute
    for an untouched final holdout.
    """

    def __init__(
        self,
        policy: CSCVPolicy | None = None,
    ) -> None:

        self.policy = (
            policy
            if policy is not None
            else CSCVPolicy()
        )

    def evaluate(
        self,
        universe: CandidateUniverse,
        *,
        as_of_utc_msc: int,
    ) -> PBOResearchReport:

        as_of = _timestamp(
            as_of_utc_msc,
            "as_of",
        )

        if not universe.complete_search_declared:
            raise OverfittingInsufficientEvidenceError(
                "INCOMPLETE_SEARCH_DECLARATION"
            )

        candidates = sorted(
            universe.candidates,
            key=lambda item: item.candidate_id,
        )

        expected = set(
            universe.expected_candidate_ids
        )

        actual = {
            candidate.candidate_id
            for candidate in candidates
        }

        if actual != expected:
            raise OverfittingInsufficientEvidenceError(
                "INCOMPLETE_CANDIDATE_UNIVERSE"
            )

        reference_periods = (
            candidates[0].period_starts_utc_msc
        )

        for candidate in candidates:

            if (
                candidate.period_starts_utc_msc
                != reference_periods
            ):
                raise OverfittingContractError(
                    "CANDIDATE_PERIOD_BASIS_MISMATCH"
                )

            if any(
                timestamp >= as_of
                for timestamp
                in candidate.available_utc_msc
            ):
                raise OverfittingInsufficientEvidenceError(
                    "CANDIDATE_RETURN_NOT_YET_AVAILABLE"
                )

        policy = self.policy

        period_count = len(
            reference_periods
        )

        block_count = policy.block_count

        if period_count % block_count != 0:
            raise OverfittingContractError(
                "RETURN_PERIOD_COUNT_NOT_DIVISIBLE"
            )

        block_size = (
            period_count // block_count
        )

        if block_size < policy.min_samples_per_block:
            raise OverfittingInsufficientEvidenceError(
                "INSUFFICIENT_SAMPLES_PER_BLOCK"
            )

        candidate_count = len(
            candidates
        )

        all_blocks = tuple(
            range(block_count)
        )

        split_results: list[
            CSCVSplitResult
        ] = []

        def selected_values(
            candidate: CandidateReturnSeries,
            blocks: tuple[int, ...],
        ) -> list[float]:

            result: list[float] = []

            for block in blocks:

                start = block * block_size

                end = start + block_size

                result.extend(
                    candidate.excess_returns[start:end]
                )

            return result

        for in_blocks in itertools.combinations(
            all_blocks,
            block_count // 2,
        ):

            in_set = set(
                in_blocks
            )

            out_blocks = tuple(
                block
                for block in all_blocks
                if block not in in_set
            )

            is_scores = [
                calculate_performance(
                    selected_values(
                        candidate,
                        in_blocks,
                    ),
                    policy.performance_metric,
                )
                for candidate in candidates
            ]

            oos_scores = [
                calculate_performance(
                    selected_values(
                        candidate,
                        out_blocks,
                    ),
                    policy.performance_metric,
                )
                for candidate in candidates
            ]

            best_is = max(
                is_scores
            )

            # Candidate IDs are sorted first.
            # Exact IS ties select lexicographically
            # smallest candidate ID.
            selected_index = is_scores.index(
                best_is
            )

            tie_count = sum(
                score == best_is
                for score in is_scores
            )

            rank = ascending_average_rank(
                oos_scores,
                selected_index,
            )

            omega = rank / (
                candidate_count + 1.0
            )

            logit = rank_logit(
                rank,
                candidate_count,
            )

            selected_oos = (
                oos_scores[selected_index]
            )

            split_results.append(
                CSCVSplitResult(
                    in_sample_blocks=in_blocks,

                    out_of_sample_blocks=out_blocks,

                    selected_candidate_id=(
                        candidates[selected_index]
                        .candidate_id
                    ),

                    selected_is_performance=best_is,

                    selected_oos_performance=(
                        selected_oos
                    ),

                    selected_oos_rank=rank,

                    relative_oos_rank=omega,

                    logit=logit,

                    is_winner_tie_count=tie_count,

                    overfitting_event=(
                        logit <= 0.0
                    ),

                    negative_oos_performance=(
                        selected_oos < 0.0
                    ),
                )
            )

        count = len(
            split_results
        )

        expected_count = math.comb(
            block_count,
            block_count // 2,
        )

        if count != expected_count:
            raise OverfittingContractError(
                "INCOMPLETE_CSCV_COMBINATIONS"
            )

        pbo = sum(
            item.overfitting_event
            for item in split_results
        ) / count

        negative_logit_ratio = sum(
            item.logit < 0.0
            for item in split_results
        ) / count

        zero_logit_ratio = sum(
            item.logit == 0.0
            for item in split_results
        ) / count

        negative_oos_ratio = sum(
            item.negative_oos_performance
            for item in split_results
        ) / count

        tie_ratio = sum(
            item.is_winner_tie_count > 1
            for item in split_results
        ) / count

        median = float(
            np.median([
                item.logit
                for item in split_results
            ])
        )

        report_id = _fingerprint({
            "schema": "PV_CSCV_PBO_V1",
            "context": asdict(universe.context),
            "universe_id": universe.universe_id,
            "search_evidence_id": (
                universe.search_evidence_id
            ),
            "expected_candidate_ids": sorted(
                expected
            ),
            "policy": asdict(policy),
            "as_of": as_of,
            "candidates": [
                asdict(candidate)
                for candidate in candidates
            ],
        })

        return PBOResearchReport(
            context=universe.context,

            universe_id=universe.universe_id,

            report_id=report_id,

            as_of_utc_msc=as_of,

            candidate_count=candidate_count,

            return_period_count=period_count,

            block_count=block_count,

            samples_per_block=block_size,

            combination_count=count,

            performance_metric=(
                policy.performance_metric
            ),

            pbo=pbo,

            strictly_negative_logit_ratio=(
                negative_logit_ratio
            ),

            zero_logit_ratio=zero_logit_ratio,

            negative_oos_performance_ratio=(
                negative_oos_ratio
            ),

            is_winner_tie_ratio=tie_ratio,

            median_logit=median,

            splits=tuple(split_results),
        )


# ========================================================
# Separate purged chronological split infrastructure
# ========================================================


@dataclass(frozen=True)
class ValidationSample:
    """Conservative information interval for one sample.

    information_start:
        Earliest raw information used by the features.

    prediction_available:
        Decision timestamp.

    label_end:
        End of the forward economic/label interval.

    outcome_available:
        Timestamp when the complete label is available.

    Intervals are treated as closed for purging.
    """

    sample_id: str

    dataset_id: str

    information_start_utc_msc: int

    prediction_available_utc_msc: int

    label_end_utc_msc: int

    outcome_available_utc_msc: int

    def __post_init__(self) -> None:

        _text(
            self.sample_id,
            "sample_id",
        )

        _text(
            self.dataset_id,
            "dataset_id",
        )

        start = _timestamp(
            self.information_start_utc_msc,
            "information_start",
        )

        prediction = _timestamp(
            self.prediction_available_utc_msc,
            "prediction_available",
        )

        end = _timestamp(
            self.label_end_utc_msc,
            "label_end",
        )

        available = _timestamp(
            self.outcome_available_utc_msc,
            "outcome_available",
        )

        if not (
            start
            <= prediction
            < end
            <= available
        ):
            raise OverfittingContractError(
                "NON_CAUSAL_VALIDATION_INTERVAL"
            )


@dataclass(frozen=True)
class PurgedValidationPolicy:

    mode: str = "FORWARD_ONLY"

    pre_test_gap_seconds: int = 0

    post_test_embargo_seconds: int = 0

    min_train_samples: int = 30

    min_test_samples: int = 10

    def __post_init__(self) -> None:

        if self.mode not in (
            "FORWARD_ONLY",
            "PURGED_BLOCK",
        ):
            raise OverfittingContractError(
                "UNSUPPORTED_VALIDATION_MODE"
            )

        _integer(
            self.pre_test_gap_seconds,
            "pre_test_gap_seconds",
        )

        _integer(
            self.post_test_embargo_seconds,
            "post_test_embargo_seconds",
        )

        _integer(
            self.min_train_samples,
            "min_train_samples",
            minimum=1,
        )

        _integer(
            self.min_test_samples,
            "min_test_samples",
            minimum=1,
        )


@dataclass(frozen=True)
class ValidationSplit:

    dataset_id: str

    split_id: str

    mode: str

    as_of_utc_msc: int

    test_start_utc_msc: int

    test_end_utc_msc: int

    protected_information_start_utc_msc: int

    protected_information_end_utc_msc: int

    train_ids: tuple[str, ...]

    test_ids: tuple[str, ...]

    purged_overlap_ids: tuple[str, ...]

    pre_gap_ids: tuple[str, ...]

    embargoed_ids: tuple[str, ...]

    future_train_excluded_ids: tuple[str, ...]

    unavailable_ids: tuple[str, ...]

    train_count: int

    test_count: int

    status: str

    live_authorized: bool = False


class PurgedValidationPlanner:
    """Generate split IDs without reading any underlying data.

    FORWARD_ONLY:
        Training must precede the test decision interval.
        Training labels must also be available before it.

    PURGED_BLOCK:
        Can retain training samples before and after the
        protected test-information interval, subject to
        purging and embargo.

        This is an offline diagnostic, not a live-causal
        walk-forward training policy.
    """

    def __init__(
        self,
        dataset_id: str,
        policy: PurgedValidationPolicy | None = None,
    ) -> None:

        self.dataset_id = _text(
            dataset_id,
            "dataset_id",
        )

        self.policy = (
            policy
            if policy is not None
            else PurgedValidationPolicy()
        )

    def plan(
        self,
        samples: Sequence[ValidationSample],
        *,
        test_start_utc_msc: int,
        test_end_utc_msc: int,
        as_of_utc_msc: int,
    ) -> ValidationSplit:

        test_start = _timestamp(
            test_start_utc_msc,
            "test_start",
        )

        test_end = _timestamp(
            test_end_utc_msc,
            "test_end",
        )

        as_of = _timestamp(
            as_of_utc_msc,
            "as_of",
        )

        if not (
            test_start < test_end <= as_of
        ):
            raise OverfittingContractError(
                "INVALID_TEST_INTERVAL"
            )

        policy = self.policy

        ordered = sorted(
            samples,
            key=lambda item: (
                item.prediction_available_utc_msc,
                item.sample_id,
            ),
        )

        seen_ids: set[str] = set()

        seen_decisions: set[int] = set()

        test_samples: list[
            ValidationSample
        ] = []

        candidate_train: list[
            ValidationSample
        ] = []

        unavailable: list[str] = []

        for sample in ordered:

            if (
                sample.prediction_available_utc_msc
                >= as_of
            ):
                continue

            if sample.dataset_id != self.dataset_id:
                raise OverfittingContractError(
                    "VALIDATION_DATASET_MISMATCH"
                )

            if sample.sample_id in seen_ids:
                raise OverfittingContractError(
                    "DUPLICATE_VALIDATION_SAMPLE"
                )

            decision = (
                sample.prediction_available_utc_msc
            )

            if decision in seen_decisions:
                raise OverfittingContractError(
                    "DUPLICATE_VALIDATION_DECISION"
                )

            seen_ids.add(
                sample.sample_id
            )

            seen_decisions.add(
                decision
            )

            inside_test = (
                test_start <= decision < test_end
            )

            if sample.outcome_available_utc_msc >= as_of:

                if inside_test:
                    raise OverfittingInsufficientEvidenceError(
                        "TEST_OUTCOME_NOT_YET_AVAILABLE"
                    )

                unavailable.append(
                    sample.sample_id
                )

                continue

            if inside_test:

                test_samples.append(
                    sample
                )

            else:

                candidate_train.append(
                    sample
                )

        if (
            len(test_samples)
            < policy.min_test_samples
        ):
            raise OverfittingInsufficientEvidenceError(
                "INSUFFICIENT_TEST_SAMPLES"
            )

        # Conservative union envelope of all protected
        # test information and outcome intervals.
        protected_start = min(
            sample.information_start_utc_msc
            for sample in test_samples
        )

        protected_end = max(
            sample.outcome_available_utc_msc
            for sample in test_samples
        )

        gap_start = (
            protected_start
            - policy.pre_test_gap_seconds * 1000
        )

        embargo_end = (
            protected_end
            + policy.post_test_embargo_seconds * 1000
        )

        train_ids: list[str] = []

        purged_ids: list[str] = []

        pre_gap_ids: list[str] = []

        embargoed_ids: list[str] = []

        future_excluded: list[str] = []

        for sample in candidate_train:

            sample_start = (
                sample.information_start_utc_msc
            )

            sample_end = (
                sample.outcome_available_utc_msc
            )

            # Closed interval overlap.
            overlaps = (
                sample_start <= protected_end
                and sample_end >= protected_start
            )

            if overlaps:

                purged_ids.append(
                    sample.sample_id
                )

                continue

            if (
                sample_end < protected_start
                and sample_end >= gap_start
            ):

                pre_gap_ids.append(
                    sample.sample_id
                )

                continue

            if (
                sample_start > protected_end
                and sample_start <= embargo_end
            ):

                embargoed_ids.append(
                    sample.sample_id
                )

                continue

            if policy.mode == "FORWARD_ONLY":

                if (
                    sample.prediction_available_utc_msc
                    >= test_start

                    or sample.outcome_available_utc_msc
                    >= test_start
                ):

                    future_excluded.append(
                        sample.sample_id
                    )

                    continue

            train_ids.append(
                sample.sample_id
            )

        if len(train_ids) < policy.min_train_samples:
            raise OverfittingInsufficientEvidenceError(
                "INSUFFICIENT_PURGED_TRAIN_SAMPLES"
            )

        test_ids = tuple(
            sample.sample_id
            for sample in test_samples
        )

        split_id = _fingerprint({
            "schema": "PV_PURGED_VALIDATION_V1",
            "dataset_id": self.dataset_id,
            "policy": asdict(policy),
            "as_of": as_of,
            "test_start": test_start,
            "test_end": test_end,
            "protected_start": protected_start,
            "protected_end": protected_end,
            "available_samples": [
                asdict(sample)
                for sample in ordered
                if (
                    sample.prediction_available_utc_msc
                    < as_of

                    and sample.outcome_available_utc_msc
                    < as_of
                )
            ],
            "train_ids": train_ids,
            "test_ids": test_ids,
            "purged_ids": purged_ids,
            "pre_gap_ids": pre_gap_ids,
            "embargoed_ids": embargoed_ids,
            "future_excluded": future_excluded,
            "unavailable_ids": unavailable,
        })

        return ValidationSplit(
            dataset_id=self.dataset_id,

            split_id=split_id,

            mode=policy.mode,

            as_of_utc_msc=as_of,

            test_start_utc_msc=test_start,

            test_end_utc_msc=test_end,

            protected_information_start_utc_msc=(
                protected_start
            ),

            protected_information_end_utc_msc=(
                protected_end
            ),

            train_ids=tuple(train_ids),

            test_ids=test_ids,

            purged_overlap_ids=tuple(
                purged_ids
            ),

            pre_gap_ids=tuple(
                pre_gap_ids
            ),

            embargoed_ids=tuple(
                embargoed_ids
            ),

            future_train_excluded_ids=tuple(
                future_excluded
            ),

            unavailable_ids=tuple(
                unavailable
            ),

            train_count=len(train_ids),

            test_count=len(test_ids),

            status=(
                "FORWARD_ONLY_SPLIT"
                if policy.mode == "FORWARD_ONLY"
                else "OFFLINE_PURGED_BLOCK_SPLIT"
            ),
        )
