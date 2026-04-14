from __future__ import annotations

import tkinter as tk
from tkinter import Event
from tkinter.scrolledtext import ScrolledText

from engine.browser_window import BrowserWindow
from engine.debug.inspector import DebugInspector
from engine.parser.html import Node
from engine.renderer.painter import RenderedElement, Renderer

TIMELINE_STAGES = ("PARSE", "STYLE", "LAYOUT", "RENDER")


class TransparentBrowserApp:
    """Main Lucid window: timeline, debug panel, render surface."""

    def __init__(
        self,
        document_tree: Node | None = None,
        debug: DebugInspector | None = None,
    ) -> None:
        self.root = tk.Tk()
        self.root.title("Lucid: Transparent Lightweight Browser Engine with Tor Routing")
        self.root.geometry("1180x700")

        self.debug = debug or DebugInspector()
        self.canvas: tk.Canvas | None = None
        self.canvas_scrollbar: tk.Scrollbar | None = None
        self.debug_panel: ScrolledText | None = None
        self.renderer: Renderer | None = None
        self.stage_label: tk.Label | None = None
        self.document_tree: Node | None = None
        self.current_stage_index = 0
        self.explain_mode = False

        self._build_ui()
        self.root.bind("o", self._toggle_overlays)
        self.root.bind("O", self._toggle_overlays)
        self.root.bind("n", self._advance_stage)
        self.root.bind("N", self._advance_stage)
        self.root.bind("e", self._toggle_explain_mode)
        self.root.bind("E", self._toggle_explain_mode)
        if document_tree is not None:
            self.render_document(document_tree)

    def _build_ui(self) -> None:
        """Build the main engine window."""
        frame = tk.Frame(self.root, padx=16, pady=16)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(0, weight=3)
        frame.columnconfigure(1, weight=2)
        frame.rowconfigure(1, weight=1)

        title = tk.Label(
            frame,
            text="Lucid: Transparent Lightweight Browser Engine with Tor Routing",
            font=("TkDefaultFont", 16, "bold"),
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w")

        self.stage_label = tk.Label(
            frame,
            text="Stage: PARSE",
            font=("TkDefaultFont", 10),
        )
        self.stage_label.grid(row=0, column=1, sticky="e", padx=(0, 112))

        browser_button = tk.Button(
            frame,
            text="Open Browser",
            command=self._open_browser_window,
        )
        browser_button.grid(row=0, column=1, sticky="e")

        canvas_frame = tk.Frame(frame)
        canvas_frame.grid(row=1, column=0, sticky="nsew", pady=(12, 0), padx=(0, 12))
        canvas_frame.columnconfigure(0, weight=1)
        canvas_frame.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            canvas_frame,
            bg="white",
            highlightthickness=0,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<Button-1>", self._handle_canvas_click)
        self.canvas.configure(yscrollcommand=self._set_canvas_scroll)

        self.canvas_scrollbar = tk.Scrollbar(canvas_frame, orient=tk.VERTICAL)
        self.canvas_scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas_scrollbar.config(command=self.canvas.yview)

        self.debug_panel = ScrolledText(
            frame,
            wrap=tk.WORD,
            width=48,
            font=("Consolas", 10),
        )
        self.debug_panel.grid(row=1, column=1, sticky="nsew", pady=(12, 0))
        self.debug_panel.insert("1.0", "Debug output will appear here.\n")
        self.debug_panel.configure(state=tk.DISABLED)

        self.renderer = Renderer(self.canvas, debug=self.debug)

    def render_document(self, document_tree: Node) -> None:

        if self.renderer is None:
            return

        self.document_tree = document_tree
        self.debug.log("TIMELINE", "Timeline ready. Press 'n' to step through stages.")
        self._show_current_stage()

    def _refresh_debug_panel(self) -> None:

        if self.debug_panel is None:
            return

        self.debug_panel.configure(state=tk.NORMAL)
        self.debug_panel.delete("1.0", tk.END)
        self.debug_panel.insert(
            "1.0",
            self.debug.to_text(
                explain_mode=self.explain_mode,
                current_stage=TIMELINE_STAGES[self.current_stage_index],
            ),
        )
        self.debug_panel.configure(state=tk.DISABLED)

    def _set_canvas_scroll(self, first: str, last: str) -> None:

        if self.canvas_scrollbar is not None:
            self.canvas_scrollbar.set(first, last)

    def _handle_canvas_click(self, event: Event[tk.Canvas]) -> None:

        if self.renderer is None:
            return

        element = self.renderer.find_element_at(event.x, event.y)
        if element is None:
            self.renderer.set_selected_element(None)
            self.debug.log("INSPECT", "No element selected")
            self._refresh_debug_panel()
            return

        self.renderer.set_selected_element(element)
        self._inspect_element(element)
        self._refresh_debug_panel()

    def _inspect_element(self, element: RenderedElement) -> None:

        node = element.node
        self.debug.log("INSPECT", "Element selected")
        self.debug.log("INSPECT", f"tag={node.tag}")
        self.debug.log("INSPECT", f"text={node.text!r}")
        self.debug.log("INSPECT", f"styles={node.styles}")
        self.debug.log(
            "INSPECT",
            f"layout=(x={element.x}, y={element.y}, width={element.width}, height={element.height})",
        )
        for message in node.why.get("styles", []):
            self.debug.log("WHY", f"styles: {message}")
        for message in node.why.get("layout", []):
            self.debug.log("WHY", f"layout: {message}")

    def _toggle_overlays(self, _event: Event[tk.Misc]) -> None:

        if self.renderer is None:
            return

        enabled = self.renderer.toggle_overlays()
        state = "enabled" if enabled else "disabled"
        self.debug.log("RENDER", f"Element overlays {state}")
        self._refresh_debug_panel()

    def _advance_stage(self, _event: Event[tk.Misc]) -> None:

        self.current_stage_index = (self.current_stage_index + 1) % len(TIMELINE_STAGES)
        stage = TIMELINE_STAGES[self.current_stage_index]
        self.debug.log("TIMELINE", f"Moved to stage: {stage}")
        self._show_current_stage()

    def _toggle_explain_mode(self, _event: Event[tk.Misc]) -> None:

        self.explain_mode = not self.explain_mode
        state = "enabled" if self.explain_mode else "disabled"
        self.debug.log("TIMELINE", f"Explain Mode {state}")
        self._show_current_stage()

    def _show_current_stage(self) -> None:

        if self.renderer is None or self.canvas is None or self.document_tree is None:
            return

        stage = TIMELINE_STAGES[self.current_stage_index]
        if self.stage_label is not None:
            explain_suffix = " | Explain Mode ON" if self.explain_mode else ""
            self.stage_label.configure(text=f"Stage: {stage}{explain_suffix}")

        self.renderer.set_selected_element(None)
        if stage == "PARSE":
            self._draw_stage_card(
                "PARSE",
                "DOM tree created.\nPress 'n' to continue to style inspection.",
            )
        elif stage == "STYLE":
            self._draw_stage_card(
                "STYLE",
                "Inline styles attached to supported elements.\nPress 'n' to continue to layout.",
            )
        elif stage == "LAYOUT":
            self.debug.log("LAYOUT", "Showing layout stage on canvas", detail=True, stage="LAYOUT")
            self.renderer.draw_stage(self.document_tree, stage="LAYOUT", explain_mode=self.explain_mode)
        else:
            self.debug.log("RENDER", "Showing render stage on canvas", detail=True, stage="RENDER")
            self.renderer.draw_stage(self.document_tree, stage="RENDER", explain_mode=self.explain_mode)

        self._update_canvas_scrollregion()
        self._refresh_debug_panel()

    def _draw_stage_card(self, stage: str, message: str) -> None:

        if self.canvas is None or self.renderer is None:
            return

        self.renderer.element_map = []
        self.renderer.selected_element = None
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 400)
        height = max(self.canvas.winfo_height(), 300)
        self.canvas.create_rectangle(40, 40, width - 40, height - 40, outline="#c8c8c8", fill="#fbfbfb")
        self.canvas.create_text(
            64,
            70,
            anchor="nw",
            text=stage,
            font=("TkDefaultFont", 18, "bold"),
            fill="#1f3a5f",
        )
        self.canvas.create_text(
            64,
            120,
            anchor="nw",
            text=message,
            font=("TkDefaultFont", 12),
            fill="#222222",
            width=max(200, width - 140),
        )
        self._update_canvas_scrollregion()

    def _update_canvas_scrollregion(self) -> None:

        if self.canvas is None:
            return

        self.canvas.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _open_browser_window(self) -> None:

        BrowserWindow(self.root)

    def run(self) -> None:

        self.root.mainloop()
