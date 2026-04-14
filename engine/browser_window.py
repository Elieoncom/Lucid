from __future__ import annotations

from urllib.parse import quote_plus, urlparse
import tkinter as tk

from engine.debug.inspector import DebugInspector
from engine.layout.flow import LayoutEngine
from engine.network.client import NetworkClient
from engine.parser.html import HTMLParser, Node
from engine.renderer.painter import Renderer


FALLBACK_HTML = """
<html>
  <body>
    <h1 style="color: #7a1f1f; font-size: 24px">Lucid Browser</h1>
    <div>
      <p>The requested page could not be rendered.</p>
      <p>{message}</p>
    </div>
  </body>
</html>
"""


class BrowserWindow:
    """Singlewindow browser wrapper"""

    def __init__(self, master: tk.Misc) -> None:
        self.window = tk.Toplevel(master)
        self.window.title("Lucid Browser")
        self.window.geometry("1100x720")

        self.url_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Enter a full URL or a search query.")
        self.canvas: tk.Canvas | None = None
        self.canvas_scrollbar: tk.Scrollbar | None = None
        self.renderer: Renderer | None = None

        self.network = NetworkClient()
        self.parser = HTMLParser()
        self.layout = LayoutEngine()
        self.debug = DebugInspector()

        self.history: list[str] = []
        self.history_index = -1

        self._build_ui()

    def _build_ui(self) -> None:

        container = tk.Frame(self.window, padx=12, pady=12)
        container.pack(fill=tk.BOTH, expand=True)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(1, weight=1)

        back_button = tk.Button(container, text="Back", width=8, command=self.go_back)
        back_button.grid(row=0, column=0, sticky="w")

        forward_button = tk.Button(container, text="Forward", width=8, command=self.go_forward)
        forward_button.grid(row=0, column=1, sticky="w", padx=(72, 0))

        url_entry = tk.Entry(container, textvariable=self.url_var)
        url_entry.grid(row=0, column=1, sticky="ew", padx=(144, 90))
        url_entry.bind("<Return>", self._handle_submit)

        go_button = tk.Button(container, text="Go", width=8, command=self.navigate_from_input)
        go_button.grid(row=0, column=1, sticky="e")

        canvas_frame = tk.Frame(container)
        canvas_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(12, 0))
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.configure(yscrollcommand=self._set_canvas_scroll)

        self.canvas_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL)
        self.canvas_scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas_scrollbar.config(command=self.canvas.yview)

        status_label = tk.Label(
            container,
            textvariable=self.status_var,
            anchor="w",
            justify=tk.LEFT,
        )
        status_label.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        self.renderer = Renderer(self.canvas, debug=self.debug)

    def _handle_submit(self, _event: tk.Event[tk.Entry]) -> None:
 
        self.navigate_from_input()

    def navigate_from_input(self) -> None:

        raw_value = self.url_var.get().strip()
        if not raw_value:
            self.status_var.set("Nothing to load.")
            return

        target = self._normalize_input(raw_value)
        self._push_history(target)
        self._load_target(target)

    def go_back(self) -> None:
        """Step backward"""
        if self.history_index <= 0:
            self.status_var.set("No previous page.")
            return

        self.history_index -= 1
        target = self.history[self.history_index]
        self.url_var.set(target)
        self._load_target(target)

    def go_forward(self) -> None:
        """Step forward"""
        if self.history_index >= len(self.history) - 1:
            self.status_var.set("No next page.")
            return

        self.history_index += 1
        target = self.history[self.history_index]
        self.url_var.set(target)
        self._load_target(target)

    def _push_history(self, target: str) -> None:

        if self.history_index < len(self.history) - 1:
            self.history = self.history[: self.history_index + 1]

        self.history.append(target)
        self.history_index = len(self.history) - 1

    def _normalize_input(self, value: str) -> str:
 
        parsed = urlparse(value)
        if parsed.scheme and parsed.netloc:
            return value
        return f"https://duckduckgo.com/?q={quote_plus(value)}"

    def _load_target(self, target: str) -> None:

        self.url_var.set(target)
        self.status_var.set(f"Loading {target} ...")
        self.window.update_idletasks()

        try:
            html = self.network.fetch(target)
            document = self.parser.parse(html)
        except Exception as exc:
            document = self._build_error_document(str(exc))
            self.status_var.set(f"Load failed: {exc}")
        else:
            self.status_var.set(self._build_status_message(target))

        canvas_width = self._current_canvas_width()
        document = self.layout.compute(document, x=24, y=24, width=canvas_width)
        self._render_document(document)

    def _build_status_message(self, target: str) -> str:

        if not self.network.last_request_info:
            return f"Loaded {target}"

        proxy = self.network.last_request_info["proxy_used"]
        size = self.network.last_request_info["response_size"]
        timing = self.network.last_request_info["request_time_ms"]
        return f"Loaded via {proxy} | {size} bytes | {timing} ms"

    def _render_document(self, document: Node) -> None:
        """Paint the current page into the browser"""
        if self.renderer is None or self.canvas is None:
            return

        self.renderer.draw(document)
        self._update_scrollregion()

    def _build_error_document(self, message: str) -> Node:
        """Fallback page"""
        safe_message = message.replace("<", "").replace(">", "")
        return self.parser.parse(FALLBACK_HTML.format(message=safe_message))

    def _current_canvas_width(self) -> int:

        if self.canvas is None:
            return 820

        width = self.canvas.winfo_width()
        return max(820, width - 48) if width > 1 else 820

    def _set_canvas_scroll(self, first: str, last: str) -> None:

        if self.canvas_scrollbar is not None:
            self.canvas_scrollbar.set(first, last)

    def _update_scrollregion(self) -> None:

        if self.canvas is None:
            return

        self.canvas.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
