from skyfield.vectorlib import VectorFunction

class SpiceKernel:
    def __getitem__(self, target: int | str) -> VectorFunction: ...
