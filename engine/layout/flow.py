"""Top to bottom layout pass"""

from __future__ import annotations

from engine.parser.html import Node


DEFAULT_WIDTH = 800
HORIZONTAL_PADDING = 16
VERTICAL_PADDING = 12
TEXT_LINE_HEIGHT = 20
EMPTY_BLOCK_HEIGHT = 24
TAG_HEIGHT_BONUS = {
    "html": 0,
    "body": 0,
    "div": 8,
    "p": 12,
    "h1": 24,
}


class LayoutEngine:

    def compute(
        self,
        document_tree: Node,
        x: int = 0,
        y: int = 0,
        width: int = DEFAULT_WIDTH,
    ) -> Node:

        self._layout_node(document_tree, x=x, y=y, width=width)
        return document_tree

    def _layout_node(self, node: Node, x: int, y: int, width: int) -> int:

        node.why["layout"] = []

        content_x = x + HORIZONTAL_PADDING
        content_y = y + VERTICAL_PADDING
        content_width = max(120, width - (HORIZONTAL_PADDING * 2))
        node.add_why("layout", "Inset from parent using layout padding.")

        current_y = content_y
        for index, child in enumerate(node.children):
            child_height = self._layout_node(
                child,
                x=content_x,
                y=current_y,
                width=content_width,
            )

            if index == 0:
                child.add_why("layout", "Placed at the top of the parent content area.")
            else:
                child.add_why("layout", "Placed below previous element due to vertical block layout.")
            current_y += child_height

        text_height = self._measure_text_height(node)
        children_height = current_y - content_y
        own_height = max(text_height, children_height, EMPTY_BLOCK_HEIGHT)
        own_height += TAG_HEIGHT_BONUS.get(node.tag, 0) + (VERTICAL_PADDING * 2)
        if node.text:
            node.add_why("layout", "Height expanded to fit text content.")
        if node.children:
            node.add_why("layout", "Height expanded to contain child elements.")
        if not node.text and not node.children:
            node.add_why("layout", "Used minimum block height because content is empty.")
        if TAG_HEIGHT_BONUS.get(node.tag, 0):
            node.add_why("layout", f"Extra height added for <{node.tag}> presentation.")

        node.layout = {
            "x": x,
            "y": y,
            "width": width,
            "height": own_height,
        }
        node.add_why("layout", "Width inherited from parent content box.")
        return own_height

    def _measure_text_height(self, node: Node) -> int:

        if not node.text:
            return 0

        font_size = self._parse_font_size(node.styles.get("font-size"))
        line_height = max(TEXT_LINE_HEIGHT, font_size + 6)

        estimated_lines = max(1, (len(node.text) // 40) + 1)
        return estimated_lines * line_height

    def _parse_font_size(self, value: str | None) -> int:

        if not value:
            return 16

        digits = "".join(character for character in value if character.isdigit())
        return int(digits) if digits else 16


def print_layout_tree(node: Node, indent: int = 0) -> None:

    prefix = "  " * indent
    print(f"{prefix}<{node.tag}> layout={node.layout}")

    for child in node.children:
        print_layout_tree(child, indent + 1)
