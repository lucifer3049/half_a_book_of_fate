from collections.abc import Iterable
from datetime import datetime

import numpy as np
from numpy.typing import NDArray

class Timescale:
    def tt_jd(
        self,
        jd: float | NDArray[np.float64],
        fraction: float | NDArray[np.float64] | None = None,
    ) -> Time: ...
    def ut1_jd(self, jd: float | NDArray[np.float64]) -> Time: ...
    def from_datetimes(self, datetime_list: Iterable[datetime]) -> Time: ...

class Time:
    # Each value is a float (or a `datetime`) for a scalar time and an array for an
    # array time.
    @property
    def tt(self) -> NDArray[np.float64] | float: ...
    @property
    def ut1(self) -> NDArray[np.float64] | float: ...
    @property
    def gast(self) -> NDArray[np.float64] | float: ...
    def utc_datetime(self) -> NDArray[np.object_] | datetime: ...
