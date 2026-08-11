"""Approval tier lookup — routing only, never auto-approval.

Source of truth: Triage Output column Q (Reviewers Required).
    =INDEX(Rules!ReviewersCol, MATCH(InvoiceAmount, Rules!MinValueCol, 1))

The workbook uses an approximate-match INDEX/MATCH against an ascending
Min Value column because that's the lookup Excel makes easy. The Rules
table actually also carries an explicit Max Value per tier, so here we use
a direct range check instead — same result for every value, just without
relying on the tier list staying sorted for correctness.
"""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ApprovalTierRule:
    min_value: Decimal
    max_value: Decimal
    reviewers_required: int
    owner_signoff_required: bool


def get_approval_tier(
    amount: Decimal, tiers: list[ApprovalTierRule]
) -> ApprovalTierRule:
    for tier in tiers:
        if tier.min_value <= amount <= tier.max_value:
            return tier
    raise ValueError(
        f"No approval tier configured covers amount {amount} — check the tier "
        "table's ranges are contiguous and unbounded at the top."
    )
