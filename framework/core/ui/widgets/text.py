"""A text that is written again without a flicker (round 68): the same words change nothing, and other words lay the
screen out again only when they take another height or width than those before."""

from __future__ import annotations

from textual.widgets import Static


class Text(Static):
    def __init__(self, content: str = "", **given):
        super().__init__(content, **given)
        self.said = content

    def update(self, content: str = "", *, layout: bool = True) -> None:
        if content == self.said:
            return
        self.said = content
        size = self.content_size
        if not self.is_mounted or not size.width:
            return super().update(content)
        super().update(content, layout=False)
        if self.wanted(size.width) != (size.width, size.height):
            self.refresh(layout=True)

    def wanted(self, width: int) -> tuple[int, int]:
        """The size the words take where the style leaves it to them."""
        styles, size = self.styles, self.content_size
        if styles.is_auto_width:
            width = self.visual.get_optimal_width(styles, self.app.size.width)
        if not styles.is_auto_height:
            return width, size.height
        height = self.visual.get_height(styles, width)
        for edge, bound in ((max, styles.min_height), (min, styles.max_height)):
            if bound is not None and bound.is_cells:
                height = edge(height, int(bound.value) - (self.gutter.height if styles.box_sizing == "border-box" else 0))
        return width, height
