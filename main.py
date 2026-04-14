"""Bootstraps the Lucid pipeline and launches the Tk shell."""

from __future__ import annotations

from engine.debug.inspector import DebugInspector
from engine.parser.html import HTMLParser, Node


FALLBACK_HTML = """
<html>
  <body>
    <h1 style="color: #7a1f1f; font-size: 24px">Lucid Browser Engine</h1>
    <div>
      <p>The requested page could not be rendered.</p>
      <p>{message}</p>
    </div>
  </body>
</html>
"""


def prompt_for_url() -> str:
    """Ask the user for a URL to load."""
    return input("Enter a URL to load: ").strip()


def count_styled_nodes(node: Node) -> int:
    """Count how many DOM nodes have inline styles attached."""
    total = 1 if node.styles else 0
    return total + sum(count_styled_nodes(child) for child in node.children)


def build_error_document(message: str) -> Node:
    """Create a small supported HTML document that displays an error."""
    safe_message = message.replace("<", "").replace(">", "")
    parser = HTMLParser()
    return parser.parse(FALLBACK_HTML.format(message=safe_message))


def main() -> None:
    """Run the fetch -> parse -> layout path and hand the result to the UI."""
    url = prompt_for_url()
    parser = HTMLParser()
    debug = DebugInspector()
    document_tree: Node

    from engine.layout.flow import LayoutEngine

    layout = LayoutEngine()

    if not url:
        debug.log("NETWORK", "No URL provided; rendering a local error page instead.")
        document_tree = build_error_document("No URL was entered.")
    else:
        try:
            from engine.network.client import NetworkClient

            network = NetworkClient()
            # Keeping the pipeline spelled out here makes the debug output line
            # up with the actual control flow instead of hiding steps in helpers.
            debug.log("NETWORK", f"Fetching HTML from {url}")
            html = network.fetch(url)
            if network.last_request_info:
                debug.log("NETWORK", f"requested_url={network.last_request_info['requested_url']}")
                debug.log(
                    "NETWORK",
                    f"proxy_used={network.last_request_info['proxy_used']}",
                    detail=True,
                )
                debug.log(
                    "NETWORK",
                    f"response_size={network.last_request_info['response_size']} bytes",
                )
                debug.log(
                    "NETWORK",
                    f"request_time={network.last_request_info['request_time_ms']} ms",
                    detail=True,
                )

            debug.log("PARSE", "Building DOM tree from fetched HTML")
            document_tree = parser.parse(html)
            debug.dump_dom_tree(document_tree)

            styled_nodes = count_styled_nodes(document_tree)
            debug.log("STYLE", f"Attached inline styles to {styled_nodes} node(s)")
            debug.dump_style_tree(document_tree)

            debug.log("LAYOUT", "Computing vertical block layout")
            layout.compute(document_tree, x=24, y=24, width=820)
            debug.dump_layout_tree(document_tree)
        except Exception as exc:
            debug.log("PARSE", f"Pipeline failed: {exc}")
            debug.log("STYLE", "Using fallback document with inline styles")
            document_tree = build_error_document(str(exc))
            debug.dump_dom_tree(document_tree)
            debug.dump_style_tree(document_tree)
            debug.log("LAYOUT", "Computing layout for fallback document")
            layout.compute(document_tree, x=24, y=24, width=820)
            debug.dump_layout_tree(document_tree)

    debug.log("RENDER", "Opening Tkinter window")
    if not document_tree.layout:
        layout.compute(document_tree, x=24, y=24, width=820)
        debug.dump_layout_tree(document_tree)

    from engine.app import TransparentBrowserApp

    app = TransparentBrowserApp(document_tree=document_tree, debug=debug)
    app.run()


if __name__ == "__main__":
    main()
