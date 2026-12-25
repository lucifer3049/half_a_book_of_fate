"""Approved AI providers and models (003 T008; data-model §2; FR-016, FR-018).

Data only: pages and settings read these codes, so no provider name is hard-coded
elsewhere. Prices are integers in micro-dollars per million tokens.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from typing import Final

#: Version of the chart fields that may be sent out (data-model §1.1). Raise it whenever
#: that allow-list changes: users must then agree again.
OUTBOUND_FIELDS_VERSION: Final = "1"


@dataclass(frozen=True, slots=True)
class ReviewModel:
    """The model that reviews an answer before display (FR-013a).

    It belongs to the same provider and to the same terms as the answering model.
    """

    id: str
    input_price: int
    output_price: int
    price_checked_on: date


@dataclass(frozen=True, slots=True)
class ModelProfile:
    id: str
    input_price: int
    output_price: int
    price_checked_on: date
    #: Codes of the retention and training texts shown before the user agrees.
    retention_code: str
    training_code: str
    terms_version: str
    review_model: ReviewModel


@dataclass(frozen=True, slots=True)
class ProviderProfile:
    code: str
    display_name: str
    #: `None`: works without a key, so it must never leave development.
    api_key_env: str | None
    models: tuple[ModelProfile, ...]


PROFILES: Final[tuple[ProviderProfile, ...]] = (
    ProviderProfile(
        code="anthropic",
        display_name="Anthropic (Claude)",
        api_key_env="ANTHROPIC_API_KEY",
        models=(
            ModelProfile(
                id="claude-opus-5-6",
                input_price=4_000_000,
                output_price=20_000_000,
                price_checked_on=date(2026, 12, 25),
                retention_code="RETENTION_30_DAYS_WITH_EXCEPTIONS",
                training_code="NOT_USED_FOR_TRAINING",
                # Provisional until the terms are checked again before launch (T033).
                terms_version="2026-12-25",
                # This price holds for prompts of up to 100,000 tokens.
                review_model=ReviewModel(
                    id="claude-haiku-5-5",
                    input_price=100_000,
                    output_price=500_000,
                    price_checked_on=date(2026, 12, 25),
                ),
            ),
        ),
    ),
)


_MOCK_MODEL: Final = replace(
    PROFILES[0].models[0],
    id="mock-1",
    retention_code="MOCK_NOTHING_SENT",
    training_code="MOCK_NOTHING_SENT",
    terms_version="1",
    review_model=replace(PROFILES[0].models[0].review_model, id="mock-review"),
)
#: This one writes a report with a section that never passes the checks.
MOCK_REPLACED_MODEL: Final = "mock-replaced"

#: For trying the page locally; `hbof.shared.config` allows it in development only and
#: it is not in `PROFILES`. Its terms code tells the page that no AI is behind it.
MOCK_PROFILE: Final = ProviderProfile(
    code="mock",
    display_name="模擬 AI（本機試用）",
    api_key_env=None,
    models=(_MOCK_MODEL, replace(_MOCK_MODEL, id=MOCK_REPLACED_MODEL)),
)


def terms_id(provider: ProviderProfile, model: ModelProfile) -> str:
    """What the user agreed to; any change of a part requires a new consent."""
    parts = (
        provider.code,
        model.id,
        model.review_model.id,
        model.terms_version,
        OUTBOUND_FIELDS_VERSION,
    )
    return "/".join(parts)


def check_terms_ids(profiles: Sequence[ProviderProfile]) -> None:
    ids = [terms_id(profile, model) for profile in profiles for model in profile.models]
    if len(set(ids)) != len(ids):
        raise ValueError("terms_id must be unique across all providers and models")
