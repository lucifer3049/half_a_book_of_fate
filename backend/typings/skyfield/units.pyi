import numpy as np
from numpy.typing import NDArray

class Angle:
    # A float for a scalar time, an array for an array time.
    @property
    def degrees(self) -> NDArray[np.float64] | float: ...
    @property
    def hours(self) -> NDArray[np.float64] | float: ...

class Distance: ...
