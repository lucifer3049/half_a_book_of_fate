from typing import Literal, Protocol

import numpy as np
from numpy.typing import NDArray
from skyfield.timelib import Time
from skyfield.units import Angle, Distance
from skyfield.vectorlib import VectorFunction

class _Frame(Protocol):
    def rotation_at(self, t: Time) -> NDArray[np.float64]: ...

class ICRF:
    def frame_latlon(self, frame: _Frame) -> tuple[Angle, Angle, Distance]: ...
    def radec(
        self, epoch: Time | float | Literal["date"] | None = None
    ) -> tuple[Angle, Angle, Distance]: ...

class Barycentric(ICRF):
    def observe(self, body: VectorFunction) -> Astrometric: ...

class Astrometric(ICRF):
    def apparent(self, deflectors: tuple[int, ...] = (10, 599, 699)) -> Apparent: ...

class Apparent(ICRF): ...
