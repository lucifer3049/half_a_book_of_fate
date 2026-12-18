from skyfield.positionlib import ICRF
from skyfield.timelib import Time

class VectorFunction:
    # Returns a `Barycentric` when the vector's center is the Solar System Barycenter
    # (code 0), a `Geocentric` when it is the Earth (399), and a plain `ICRF` otherwise.
    def at(self, t: Time) -> ICRF: ...
