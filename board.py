class Board:
    EMPTY = -1

    def __init__(self, n=8, cols=None):
        self.n = n
        self.cols = [self.EMPTY] * n if cols is None else list(cols)

    def resize(self, n):
        self.n = n
        self.clear()

    def clear(self):
        self.cols = [self.EMPTY] * self.n

    def toggle(self, row, col):
        self.cols[row] = self.EMPTY if self.cols[row] == col else col

    def placed(self):
        return [(r, c) for r, c in enumerate(self.cols) if c != self.EMPTY]

    def count(self):
        return len(self.placed())

    @staticmethod
    def threatens(a, b):
        return a[0] == b[0] or a[1] == b[1] or abs(a[0] - b[0]) == abs(a[1] - b[1])

    def threats(self):
        spots = self.placed()
        return [(a, b) for i, a in enumerate(spots) for b in spots[i + 1:] if self.threatens(a, b)]

    def clashes(self, row, col):
        return any(self.threatens((r, c), (row, col)) for r, c in self.placed())

    def is_solution(self):
        return self.count() == self.n and not self.threats()
