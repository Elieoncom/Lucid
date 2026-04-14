"""Canvas renderer for Lucid."""

from __future__ import annotations

from dataclasses import dataclass
import tkinter as tk
import time

from engine.debug.inspector import DebugInspector
from engine.parser.html import Node


BOX_FILL = "#f7f7f7"
BOX_OUTLINE = "#b8b8b8"
TEXT_COLOR = "#111111"
OVERLAY_OUTLINE = "#4c89d9"
HIGHLIGHT_OUTLINE = "#d9485f"
VISUAL_LAYER_TAG = "visual-layer"


@dataclass(slots=True)
class RenderedElement:
    """One drawn element plus the box it occupies on the canvas."""

    node: Node
    x: int
    y: int
    width: int
    height: int


class Renderer:
    """Draw Lucid boxes and text onto a Tkinter canvas."""

    def __init__(self, canvas: tk.Canvas, debug: DebugInspector | None = None) -> None:
        self.canvas = canvas
        self.debug = debug
        self.element_map: list[RenderedElement] = []
        self.selected_element: RenderedElement | None = None
        self.overlays_enabled = False

    def draw(self, layout_tree: Node) -> None:
        """Render a laid out DOM tree onto the canvas."""
        self.draw_stage(layout_tree, stage="RENDER", explain_mode=False)

    def draw_stage(self, layout_tree: Node, *, stage: str, explain_mode: bool) -> None:
        """Render a document according to the active educational stage."""
        self.canvas.delete("all")
        self.element_map = []
        if self.debug is not None:
            self.debug.log("RENDER", "Cleared canvas", detail=True)
            self.debug.log("RENDER", "Reset element map", detail=True)
        if stage == "LAYOUT":
            self._draw_node(layout_tree, show_text=False, explain_mode=explain_mode)
        elif stage == "RENDER":
            self._draw_node(layout_tree, show_text=True, explain_mode=explain_mode)
        self._refresh_visual_layers()

    def find_element_at(self, x: int, y: int) -> RenderedElement | None:
        """Return the topmost rendered element whose bounds contain the point."""
        # Children are painted after parents, so scanning backward finds the
        # deepest visible match first.
        for element in reversed(self.element_map):
            within_x = element.x <= x <= element.x + element.width
            within_y = element.y <= y <= element.y + element.height
            if within_x and within_y:
                return element
        return None

    def set_selected_element(self, element: RenderedElement | None) -> None:
        """Update the currently highlighted element."""
        self.selected_element = element
        self._refresh_visual_layers()

    def toggle_overlays(self) -> bool:
        """Flip overlay visibility and return the new state."""
        self.overlays_enabled = not self.overlays_enabled
        self._refresh_visual_layers()
        return self.overlays_enabled

    def _draw_node(self, node: Node, *, show_text: bool, explain_mode: bool) -> None:
        """Draw one node and then recurse into its children."""
        x = node.layout.get("x", 0)
        y = node.layout.get("y", 0)
        width = node.layout.get("width", 0)
        height = node.layout.get("height", 0)
        self.element_map.append(
            RenderedElement(
                node=node,
                x=x,
                y=y,
                width=width,
                height=height,
            )
        )

        # The boxes stay visible on purpose — they're part of the teaching tool,
        # not just scaffolding behind the text.
        self.canvas.create_rectangle(
            x,
            y,
            x + width,
            y + height,
            outline=BOX_OUTLINE,
            fill=BOX_FILL,
        )
        if self.debug is not None:
            self.debug.log(
                "RENDER",
                f"Drew box for <{node.tag}> at ({x}, {y}) size {width}x{height}",
                detail=True,
            )
            self.debug.log(
                "RENDER",
                f"Tracked <{node.tag}> in element_map with bounds ({x}, {y}, {width}, {height})",
                detail=True,
            )

        if explain_mode:
            self._flash_processing_highlight(x, y, width, height)

        if show_text and node.text:
            # Font choice stays deliberately simple: enough to distinguish
            # headings from paragraphs without dragging in a style system.
            self.canvas.create_text(
                x + 12,
                y + 12,
                anchor="nw",
                text=node.text,
                fill=node.styles.get("color", TEXT_COLOR),
                font=self._resolve_font(node),
                width=max(40, width - 24),
            )
            if self.debug is not None:
                self.debug.log(
                    "RENDER",
                    f"Drew text for <{node.tag}>: {node.text!r}",
                    detail=True,
                )

        for child in node.children:
            self._draw_node(child, show_text=show_text, explain_mode=explain_mode)

    def _refresh_visual_layers(self) -> None:
        """Redraw overlays and selection after the main pass."""
        self.canvas.delete(VISUAL_LAYER_TAG)
        if self.overlays_enabled:
            self._draw_overlays()
        if self.selected_element is not None:
            self._draw_selection_highlight(self.selected_element)

    def _draw_overlays(self) -> None:
        """Draw thin rectangles around every rendered element."""
        for element in self.element_map:
            self.canvas.create_rectangle(
                element.x,
                element.y,
                element.x + element.width,
                element.y + element.height,
                outline=OVERLAY_OUTLINE,
                dash=(3, 2),
                width=1,
                tags=VISUAL_LAYER_TAG,
            )

        if self.debug is not None:
            self.debug.log(
                "RENDER",
                f"Overlay enabled for {len(self.element_map)} element(s)",
                detail=True,
            )

    def _draw_selection_highlight(self, element: RenderedElement) -> None:
        """Draw a bold border around the selected element."""
        self.canvas.create_rectangle(
            element.x - 2,
            element.y - 2,
            element.x + element.width + 2,
            element.y + element.height + 2,
            outline=HIGHLIGHT_OUTLINE,
            width=3,
            tags=VISUAL_LAYER_TAG,
        )

        if self.debug is not None:
            self.debug.log(
                "RENDER",
                f"Highlighted <{element.node.tag}> at ({element.x}, {element.y}) size {element.width}x{element.height}",
                detail=True,
            )

    def _flash_processing_highlight(self, x: int, y: int, width: int, height: int) -> None:
        """Briefly flash the element being processed in Explain Mode."""
        flash_id = self.canvas.create_rectangle(
            x - 1,
            y - 1,
            x + width + 1,
            y + height + 1,
            outline="#f59e0b",
            width=2,
            tags=VISUAL_LAYER_TAG,
        )
        self.canvas.update_idletasks()
        time.sleep(0.03)
        self.canvas.delete(flash_id)

    def _resolve_font(self, node: Node) -> tuple[str, int, str]:
        font_size = self._parse_font_size(node.styles.get("font-size"))

        if node.tag == "h1":
            return ("TkDefaultFont", max(20, font_size), "bold")
        if node.tag == "p":
            return ("TkDefaultFont", max(12, font_size), "normal")
        return ("TkDefaultFont", max(12, font_size), "normal")

    def _parse_font_size(self, value: str | None) -> int:

        if not value:
            return 16

        digits = "".join(character for character in value if character.isdigit())
        return int(digits) if digits else 16
