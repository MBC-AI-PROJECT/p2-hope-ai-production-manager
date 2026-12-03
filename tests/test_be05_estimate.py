from dataclasses import FrozenInstanceError
from decimal import Decimal, ROUND_HALF_UP

import pytest

from backend.finance.estimate import (
    MAX_KRW, MAX_DB_INT, EstimateError, EstimateLine, RateSnapshot,
    RatePolicy, calculate_estimate, round_bps,
)

POLICY = RatePolicy(frozenset({0, 1000}), frozenset({0, 1000}))


def line(price, quantity=1, days=1):
    return EstimateLine(RateSnapshot("SYNTHETIC-RATE", 1, price), quantity, days)


def calc(lines, fee=1000, tax=1000):
    return calculate_estimate(lines, fee_bps=fee, tax_bps=tax, policy=POLICY)


def test_master_plan_example():
    result = calc([line(600000, 2), line(200000, 2)])
    assert (result.subtotal_krw, result.fee_krw, result.taxable_krw,
            result.tax_krw, result.total_krw) == (1600000, 160000, 1760000, 176000, 1936000)
    assert [item.amount_krw for item in result.items] == [1200000, 400000]
    assert result.items[0].rate_version == 1
    assert result.currency == "KRW"


def test_evaluation_example():
    assert calc([line(300000, 2), line(80000)]).total_krw == 822800


def test_days_and_snapshot():
    result = calc([EstimateLine(RateSnapshot("R", 3, 200000), 2, 3)], 0, 0)
    assert result.total_krw == 1200000
    assert result.items[0].rate_version == 3
    with pytest.raises(FrozenInstanceError):
        setattr(result.items[0], "unit_price_krw", 1)


@pytest.mark.parametrize("amount,bps", [(300005,1000),(4,1000),(5,1000),(6,1000),
    (1,5000),(935000,1000),(MAX_KRW,9999),(MAX_KRW,10000),(0,0)])
def test_rounding_independent_decimal(amount,bps):
    expected = int((Decimal(amount)*bps/10000).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    assert round_bps(amount,bps) == expected


@pytest.mark.parametrize("bad", [0,-1,1.0,"1",True,None,MAX_DB_INT+1])
def test_invalid_quantity_or_days(bad):
    with pytest.raises(EstimateError):
        line(100, bad, 1)
    with pytest.raises(EstimateError):
        line(100, 1, bad)


@pytest.mark.parametrize("bad", [-1,1.0,"1",False,None,MAX_KRW+1])
def test_invalid_price(bad):
    with pytest.raises(EstimateError):
        line(bad)


@pytest.mark.parametrize("bad", [-1,10001,True,1000.0,"1000",500])
def test_invalid_or_disallowed_bps(bad):
    with pytest.raises(EstimateError):
        calc([line(100)], bad, 1000)
    with pytest.raises(EstimateError):
        calc([line(100)], 1000, bad)


def test_empty_and_untrusted_shape():
    for lines in ([], (), [{"unit_price_krw":1}], None):
        with pytest.raises(EstimateError):
            calc(lines)
    with pytest.raises(EstimateError):
        calculate_estimate([line(1)], fee_bps=0, tax_bps=0, policy=None)  # pyright: ignore[reportArgumentType]  # Exercise runtime rejection.


def test_policy_requires_explicit_valid_allowlist():
    for options in (frozenset(), frozenset({True}), frozenset({10001}), {1000}):
        with pytest.raises(EstimateError):
            RatePolicy(options, frozenset({1000}))  # pyright: ignore[reportArgumentType]  # Invalid allowlist type.


def test_snapshot_validation():
    for key, version, currency in (("",1,"KRW"),("R",0,"KRW"),("R",True,"KRW"),("R",1,"USD")):
        with pytest.raises(EstimateError):
            RateSnapshot(key,version,100,currency)


def test_money_boundary_and_overflow():
    assert calc([line(MAX_KRW)],0,0).total_krw == MAX_KRW
    for lines, fee, tax in (([line(MAX_KRW,2)],0,0),([line(MAX_KRW),line(1)],0,0),
                            ([line(MAX_KRW)],1000,0),([line(MAX_KRW)],0,1000)):
        with pytest.raises(EstimateError):
            calc(lines,fee,tax)


def test_zero_price_and_rounding_sequence():
    assert calc([line(0)]).total_krw == 0
    result = calc([line(5)])
    assert (result.fee_krw,result.taxable_krw,result.tax_krw,result.total_krw) == (1,6,1,7)
