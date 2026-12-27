"""A hard limit on what one evaluation can spend."""
from decimal import Decimal

MAX_CAP = Decimal(5)  # US dollars. A higher cap needs a change here, in a reviewed commit.
MILLION = 1_000_000


class CapReached(Exception):
    """The next request could cost more than what is left."""


class Budget:
    """Counts every request at its highest possible price before it is sent, then corrects that."""

    def __init__(self, cap: Decimal, input_price: Decimal, output_price: Decimal) -> None:
        """Prices are in US dollars for a million tokens."""
        for amount in (cap, input_price, output_price):
            if not amount.is_finite() or amount <= 0:
                raise ValueError("the cap and both prices must be more than zero")
        if cap > MAX_CAP:
            raise ValueError(f"the cap can't be more than ${MAX_CAP}")
        self.cap, self.spent = cap, Decimal(0)
        self._input_price, self._output_price = input_price, output_price

    def reserve(self, input_tokens: int, output_tokens: int) -> Decimal:
        """Call this before a request, with the most tokens it can use."""
        most = self._cost(input_tokens, output_tokens)
        if self.spent + most > self.cap:
            raise CapReached
        self.spent += most
        return most

    def settle(self, reserved: Decimal, input_tokens: int, output_tokens: int) -> None:
        """Call this with what the request really used. Without this call, the highest price stands."""
        for tokens in (input_tokens, output_tokens):
            if not isinstance(tokens, int) or tokens < 0:
                raise ValueError("the API didn't say how many tokens it used")
        cost = self._cost(input_tokens, output_tokens)
        self.spent += cost - reserved
        if cost > reserved:
            raise ValueError("a request cost more than its highest possible price, so the cap can't be trusted")

    def _cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        return (input_tokens * self._input_price + output_tokens * self._output_price) / MILLION
