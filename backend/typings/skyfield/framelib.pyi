import numpy as np
from numpy.typing import NDArray
from skyfield.timelib import Time

# At runtime `ecliptic_frame` is the sole instance of a class of the same name.
class _EclipticFrame:
    @staticmethod
    def rotation_at(t: Time) -> NDArray[np.float64]: ...

ecliptic_frame: _EclipticFrame
