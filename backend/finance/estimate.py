"""Pure KRW estimate calculation; inputs must be trusted server rate snapshots."""
from dataclasses import dataclass

MAX_KRW = 9_007_199_254_740_991
MAX_DB_INT = 2_147_483_647


class EstimateError(ValueError):
    """Invalid estimate calculation input or policy."""


def checked_int(value: int, name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise EstimateError(f"{name}: expected integer in [{minimum}, {maximum}]")
    return value


def money(value: int) -> int:
    return checked_int(value, "amount_krw", 0, MAX_KRW)


def round_bps(amount: int, bps: int) -> int:
    money(amount)
    checked_int(bps, "bps", 0, 10000)
    return money((amount * bps + 5000) // 10000)


@dataclass(frozen=True)
class RatePolicy:
    """Explicit server-owned allowlists; no implicit business defaults."""
    fee_options: frozenset[int]
    tax_options: frozenset[int]

    def __post_init__(self):
        for options in (self.fee_options, self.tax_options):
            if type(options) is not frozenset or not options:
                raise EstimateError("policy requires nonempty frozensets")
            for option in options:
                checked_int(option, "policy bps", 0, 10000)


@dataclass(frozen=True)
class RateSnapshot:
    """Internal input only: resolved by the server, never trusted from HTTP."""
    rate_id: str
    rate_version: int
    unit_price_krw: int
    currency: str = "KRW"

    def __post_init__(self):
        if type(self.rate_id) is not str or not self.rate_id.strip():
            raise EstimateError("rate_id required")
        checked_int(self.rate_version, "rate_version", 1, MAX_DB_INT)
        money(self.unit_price_krw)
        if self.currency != "KRW":
            raise EstimateError("currency must be KRW")


@dataclass(frozen=True)
class EstimateLine:
    rate: RateSnapshot
    quantity: int
    days: int

    def __post_init__(self):
        if type(self.rate) is not RateSnapshot:
            raise EstimateError("server rate snapshot required")
        checked_int(self.quantity, "quantity", 1, MAX_DB_INT)
        checked_int(self.days, "days", 1, MAX_DB_INT)


@dataclass(frozen=True)
class CalculatedLine:
    rate_id: str
    rate_version: int
    unit_price_krw: int
    quantity: int
    days: int
    amount_krw: int


@dataclass(frozen=True)
class EstimateResult:
    items: tuple[CalculatedLine, ...]
    fee_bps: int
    tax_bps: int
    subtotal_krw: int
    fee_krw: int
    taxable_krw: int
    tax_krw: int
    total_krw: int
    currency: str = "KRW"


def calculate_estimate(lines: list[EstimateLine] | tuple[EstimateLine, ...], *,
                       fee_bps: int, tax_bps: int, policy: RatePolicy) -> EstimateResult:
    """Compute immutable totals without database, network or side effects."""
    if type(policy) is not RatePolicy:
        raise EstimateError("server policy required")
    checked_int(fee_bps, "fee_bps", 0, 10000)
    checked_int(tax_bps, "tax_bps", 0, 10000)
    if fee_bps not in policy.fee_options or tax_bps not in policy.tax_options:
        raise EstimateError("rate not allowed by server policy")
    if type(lines) not in (list, tuple) or not lines:
        raise EstimateError("nonempty estimate lines required")
    items = []
    subtotal = 0
    for line in lines:
        if type(line) is not EstimateLine:
            raise EstimateError("invalid estimate line")
        rate = line.rate
        amount = money(rate.unit_price_krw * line.quantity * line.days)
        subtotal = money(subtotal + amount)
        items.append(CalculatedLine(rate.rate_id, rate.rate_version, rate.unit_price_krw,
                                    line.quantity, line.days, amount))
    fee = round_bps(subtotal, fee_bps)
    taxable = money(subtotal + fee)
    tax = round_bps(taxable, tax_bps)
    total = money(taxable + tax)
    return EstimateResult(tuple(items), fee_bps, tax_bps, subtotal, fee, taxable, tax, total)
