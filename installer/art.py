"""Render the existing controller drawings once, without a connected device."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SeatLink"))
from diagram import Art, Image, S, draw_sem


class PositionedArt(Art):
    def __init__(self, canvas, x, y):
        super().__init__(canvas)
        self.x, self.y = x, y

    def box(self, x, y, *args):
        super().box(x + self.x, y + self.y, *args)

    def text(self, x, y, *args):
        super().text(x + self.x, y + self.y, *args)

    def disc(self, x, y, *args):
        super().disc(x + self.x, y + self.y, *args)

    def offset(self, pts):
        return [v + (self.y if i % 2 else self.x) for i, v in enumerate(pts)]

    def poly(self, pts, *args):
        super().poly(self.offset(pts), *args)

    def line(self, pts, *args):
        super().line(self.offset(pts), *args)


canvas = Image.new("RGBA", (620*S, 460*S))
for left, x in [(True, -74), (False, 214)]:
    stick = PositionedArt(canvas, x, -28)
    stick.grip(left, 70)
    stick.base(258)
draw_sem(PositionedArt(canvas, 70, 24))
canvas.save("build/sticks.png")
