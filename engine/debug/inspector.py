"""Debug stream"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from engine.parser.html import Node


@dataclass(slots=True)
class DebugEntry:

    step: str
    message: str
    detail: bool = False
    stage: str | None = None

    def format(self) -> str:

        return f"[{self.step}] {self.message}"


@dataclass(slots=True)
class DebugInspector:

    entries: list[DebugEntry] = field(default_factory=list)

    def log(
        self,
        step: str,
        message: str,
        *,
        detail: bool = False,
        stage: str | None = None,
    ) -> None:

        entry = DebugEntry(step=step, message=message, detail=detail, stage=stage or step)
        self.entries.append(entry)
        print(entry.format())

    def extend(
        self,
        step: str,
        lines: Iterable[str],
        *,
        detail: bool = True,
        stage: str | None = None,
    ) -> None:

        for line in lines:
            entry = DebugEntry(step=step, message=line, detail=detail, stage=stage or step)
            self.entries.append(entry)
            print(entry.format())

    def dump_dom_tree(self, root: Node) -> None:

        self.log("PARSE", "DOM tree:", detail=True, stage="PARSE")
        self.extend("PARSE", _format_dom_lines(root), detail=True, stage="PARSE")

    def dump_style_tree(self, root: Node) -> None:

        self.log("STYLE", "Applied styles:", detail=True, stage="STYLE")
        self.extend("STYLE", _format_style_lines(root), detail=True, stage="STYLE")

    def dump_layout_tree(self, root: Node) -> None:

        self.log("LAYOUT", "Layout boxes:", detail=True, stage="LAYOUT")
        self.extend("LAYOUT", _format_layout_lines(root), detail=True, stage="LAYOUT")

    def to_text(
        self,
        *,
        explain_mode: bool = False,
        current_stage: str | None = None,
    ) -> str:

        visible_lines: list[str] = []
        for entry in self.entries:
            if current_stage is not None and entry.stage not in {current_stage, "NETWORK", "INSPECT", "WHY", "TIMELINE"}:
                continue
            if not explain_mode and entry.detail:
                continue
            visible_lines.append(entry.format())
        return "\n".join(visible_lines)


def _format_dom_lines(node: Node, indent: int = 0) -> list[str]:

    prefix = "  " * indent
    text = f": {node.text}" if node.text else ""
    lines = [f"{prefix}<{node.tag}>{text}"]
    for child in node.children:
        lines.extend(_format_dom_lines(child, indent + 1))
    return lines


def _format_style_lines(node: Node, indent: int = 0) -> list[str]:

    prefix = "  " * indent
    lines = [f"{prefix}<{node.tag}> styles={node.styles}"]
    for child in node.children:
        lines.extend(_format_style_lines(child, indent + 1))
    return lines


def _format_layout_lines(node: Node, indent: int = 0) -> list[str]:

    prefix = "  " * indent
    lines = [f"{prefix}<{node.tag}> layout={node.layout}"]
    for child in node.children:
        lines.extend(_format_layout_lines(child, indent + 1))
    return lines
