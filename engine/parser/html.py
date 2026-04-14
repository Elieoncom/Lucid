"""HTML parser"""

from __future__ import annotations

from dataclasses import dataclass, field
import re


SUPPORTED_TAGS = {"html", "body", "div", "p", "h1"}
TOKEN_PATTERN = re.compile(r"(</?[a-zA-Z!?][^>]*>)")
OPENING_TAG_PATTERN = re.compile(r"^<\s*([a-zA-Z0-9]+)([^>]*)>$")
STYLE_ATTRIBUTE_PATTERN = re.compile(r'style\s*=\s*"([^"]*)"')
SCRIPT_OR_STYLE_PATTERN = re.compile(
    r"<(script|style)\b[^>]*>.*?</\1\s*>",
    re.IGNORECASE | re.DOTALL,
)
SUPPORTED_STYLES = {"color", "font-size"}


@dataclass(slots=True)
class Node:

    tag: str
    text: str = ""
    children: list["Node"] = field(default_factory=list)
    styles: dict[str, str] = field(default_factory=dict)
    layout: dict[str, int] = field(default_factory=dict)
    why: dict[str, list[str]] = field(
        default_factory=lambda: {"styles": [], "layout": []}
    )

    def add_child(self, child: "Node") -> None:

        self.children.append(child)

    def add_text(self, content: str) -> None:

        normalized = " ".join(content.split())
        if not normalized:
            return

        if self.text:
            self.text = f"{self.text} {normalized}"
        else:
            self.text = normalized

    def add_why(self, category: str, message: str) -> None:

        self.why.setdefault(category, []).append(message)


class HTMLParser:


    def parse(self, source: str) -> Node:

        source = self._prepare_source(source)
        root = Node(tag="document")
        stack = [root]

        for token in self._tokenize(source):
            if token.startswith("<"):

                self._handle_tag(token, stack)
            else:
                stack[-1].add_text(token)

        if len(stack) != 1:
            open_tags = ", ".join(node.tag for node in stack[1:])
            raise ValueError(f"Unclosed tags found: {open_tags}")

        if len(root.children) != 1:
            raise ValueError("Expected exactly one top-level <html> element")

        return root.children[0]

    def _tokenize(self, source: str) -> list[str]:

        return [part for part in TOKEN_PATTERN.split(source) if part and part.strip()]

    def _prepare_source(self, source: str) -> str:

        return SCRIPT_OR_STYLE_PATTERN.sub("", source)

    def _handle_tag(self, token: str, stack: list[Node]) -> None:

        if self._is_ignored_tag(token):
            return

        if token.startswith("</"):
            tag_name = token.strip("<>/ ").lower()
            if tag_name not in SUPPORTED_TAGS:
                return

            if len(stack) == 1:
                raise ValueError(f"Unexpected closing tag: {tag_name}")

            current = stack.pop()
            if current.tag != tag_name:
                raise ValueError(
                    f"Mismatched closing tag: expected </{current.tag}>, got </{tag_name}>"
                )
            return

        tag_name, styles = self._parse_opening_tag(token)
        if tag_name is None:
            return

        node = Node(tag=tag_name, styles=styles)
        self._add_style_explanations(node)

        stack[-1].add_child(node)
        stack.append(node)

    def _parse_opening_tag(self, token: str) -> tuple[str | None, dict[str, str]]:

        match = OPENING_TAG_PATTERN.match(token.strip())
        if not match:
            raise ValueError(f"Invalid opening tag: {token}")

        tag_name = match.group(1).lower()
        if tag_name not in SUPPORTED_TAGS:
            return None, {}

        attributes = match.group(2)
        styles = self._parse_styles(attributes)
        return tag_name, styles

    def _is_ignored_tag(self, token: str) -> bool:

        stripped = token.strip()
        return (
            stripped.startswith("<!")
            or stripped.startswith("<?")
            or stripped.startswith("<!--")
        )

    def _parse_styles(self, attributes: str) -> dict[str, str]:

        match = STYLE_ATTRIBUTE_PATTERN.search(attributes)
        if not match:
            return {}

        styles: dict[str, str] = {}
        declarations = match.group(1).split(";")
        for declaration in declarations:
            if ":" not in declaration:
                continue

            property_name, value = declaration.split(":", 1)
            property_name = property_name.strip().lower()
            value = value.strip()

            if property_name in SUPPORTED_STYLES and value:
                styles[property_name] = value

        return styles

    def _add_style_explanations(self, node: Node) -> None:

        if not node.styles:
            node.add_why("styles", "No supported inline styles were applied.")
            return

        if "color" in node.styles:
            node.add_why("styles", "Color applied from inline style.")
        if "font-size" in node.styles:
            node.add_why("styles", "Font size applied from inline style.")


def print_dom_tree(node: Node, indent: int = 0) -> None:

    prefix = "  " * indent
    text = f": {node.text}" if node.text else ""
    styles = f" styles={node.styles}" if node.styles else " styles={}"
    print(f"{prefix}<{node.tag}>{text}{styles}")

    for child in node.children:
        print_dom_tree(child, indent + 1)
