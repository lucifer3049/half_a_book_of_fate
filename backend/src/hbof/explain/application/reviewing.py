"""The calls to the reviewer model (003 T023a, T052; FR-013a, research R-07a)."""

from __future__ import annotations

import asyncio
from collections.abc import Collection, Mapping, Sequence
from typing import Final

from hbof.explain.application.ai_review import (
    REVIEW_PROMPT,
    REVIEW_PROMPT_VERSION,
    REVIEW_SCHEMA,
    objections_of,
)
from hbof.explain.application.metered import MeteredProvider, PaidCall
from hbof.explain.application.models import Limits
from hbof.explain.domain.errors import ExplainError
from hbof.explain.infrastructure.usage import Purpose
from hbof.shared.llm.profiles import ModelProfile
from hbof.shared.llm.provider import ProviderResult

#: The key of an answer, which has only one section.
BODY: Final = "body"

#: The codes against a text, each with the words it is about.
type Objections = dict[str, list[str]]


def review_call(model: ModelProfile, limits: Limits) -> PaidCall:
    return PaidCall(
        purpose=Purpose.REVIEW,
        model=model.review_model,
        system=REVIEW_PROMPT,
        prompt_version=REVIEW_PROMPT_VERSION,
        output_schema=REVIEW_SCHEMA,
        seconds=limits.review_seconds,
        max_output_tokens=limits.max_review_tokens,
    )


async def review_sections(
    metered: MeteredProvider, call: PaidCall, content: str, keys: Collection[str]
) -> dict[str, Objections]:
    """What one call has against the sections; those that passed are left out."""

    async def judge(result: ProviderResult) -> tuple[dict[str, Objections], str]:
        objections = objections_of(result, keys)
        return objections, "rejected" if objections else "passed"

    return await metered.generate(call, content, judge)


async def review_parts(
    metered: MeteredProvider, call: PaidCall, contents: Sequence[str]
) -> Objections:
    """What the reviewer has against any part of an answer, all read at the same time.

    `ExplainError` when a part was not reviewed: then the text was not either.
    """

    async def review(content: str) -> Mapping[str, Objections] | ExplainError:
        try:
            return await review_sections(metered, call, content, [BODY])
        except ExplainError as error:
            # Raised here it would stop the others, which are paid for by now.
            return error

    async with asyncio.TaskGroup() as group:
        tasks = [group.create_task(review(content)) for content in contents]
    joined: Objections = {}
    for task in tasks:
        verdict = task.result()
        if isinstance(verdict, ExplainError):
            raise verdict
        for code, quotes in verdict.get(BODY, {}).items():
            joined.setdefault(code, []).extend(quotes)
    return joined
