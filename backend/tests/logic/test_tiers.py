from decimal import Decimal

import pytest

from app.logic.tiers import ApprovalTierRule, get_approval_tier

TIERS = [
    ApprovalTierRule(Decimal("0"), Decimal("999.99"), 1, False),
    ApprovalTierRule(Decimal("1000"), Decimal("9999.99"), 2, False),
    ApprovalTierRule(Decimal("10000"), Decimal("999999999"), 2, True),
]


def test_tier_1_lower_boundary():
    tier = get_approval_tier(Decimal("0.00"), TIERS)
    assert tier.reviewers_required == 1
    assert tier.owner_signoff_required is False


def test_tier_1_upper_boundary():
    tier = get_approval_tier(Decimal("999.99"), TIERS)
    assert tier.reviewers_required == 1


def test_tier_2_lower_boundary_just_above_tier_1():
    tier = get_approval_tier(Decimal("1000.00"), TIERS)
    assert tier.reviewers_required == 2
    assert tier.owner_signoff_required is False


def test_tier_2_upper_boundary():
    tier = get_approval_tier(Decimal("9999.99"), TIERS)
    assert tier.reviewers_required == 2
    assert tier.owner_signoff_required is False


def test_tier_3_requires_owner_signoff():
    tier = get_approval_tier(Decimal("10000.00"), TIERS)
    assert tier.reviewers_required == 2
    assert tier.owner_signoff_required is True


def test_tier_3_large_value():
    tier = get_approval_tier(Decimal("500000.00"), TIERS)
    assert tier.owner_signoff_required is True


def test_amount_outside_all_tiers_raises():
    with pytest.raises(ValueError):
        get_approval_tier(Decimal("-1.00"), TIERS)
