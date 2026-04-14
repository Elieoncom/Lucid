# Lucid — Transparent Lightweight Browser Engine

A transparent, inspectable browser engine built to expose how the web actually works.

Lucid turns the browser pipeline into something you can see, step through, and understand — from raw HTML to rendered output.

Instead of hiding complexity, Lucid makes every stage visible:
parse → style → layout → render

Click anything on screen and see exactly:
- where it came from
- how it was styled
- how it was laid out
- why it ended up there

This is not a production browser.

This is a system you can understand.

---

## 🔵 Preview

![Lucid Preview](./assets/lucid.png)

---

## 🔵 Contents

- [Core Philosophy](#core-philosophy)
- [Features](#features)
- [Architecture](#architecture)
- [Rendering Pipeline](#rendering-pipeline)
- [Educational Angle](#educational-angle)
- [How to Run](#how-to-run)
- [Controls / Usage](#controls--usage)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Author](#author)

## Core Philosophy

The rule behind this project is simple: nothing important should be hidden.

That affects the design everywhere:

- The DOM nodes carry their own styles, layout data, and short human-readable explanations.
- The renderer keeps an `element_map` of everything it drew, including the DOM node reference and bounding box.
- Clicking a rendered element shows not just what it is, but why it looks and behaves the way it does.
- The debug panel is not an afterthought. It is part of the engine.
- The pipeline can be stepped through stage by stage instead of only showing the final frame.

Lucid is also intentionally lightweight. It uses Python 3, Tkinter, and one real dependency for networking. There is no framework stack, no CSS engine, no JavaScript runtime, and no hidden browser magic. The point is not completeness. The point is clarity.

## Features

### HTML parsing to DOM

- Supports a focused subset of tags: `html`, `body`, `div`, `p`, `h1`
- Builds a DOM tree using a stack-based parser
- Ignores declarations like `<!doctype html>` and skips unsupported tags instead of failing the entire pipeline
- Strips `script` and `style` blocks before tokenization so noisy real-world pages are less likely to break parsing

### Basic CSS handling

- Supports inline styles only
- Currently understands:
  - `color`
  - `font-size`
- Styles are attached directly to DOM nodes during parsing

### Layout engine

- Uses a vertical block layout model
- Every supported element becomes a block box
- Children are laid out top-to-bottom inside the parent content area
- Each node receives:
  - `x`
  - `y`
  - `width`
  - `height`

### Rendering system

- Renders to a Tkinter `Canvas`
- Draws element rectangles so structure is visible
- Draws text inside those boxes using lightweight rules
- Treats `h1` as larger bold text and `p` as normal text
- Supports scrollable render panels in the Tkinter UI

### Tor-based networking

- Fetches remote HTML through a SOCKS5 proxy
- Tries:
  - `127.0.0.1:9050`
  - `127.0.0.1:9150`
- Works with both a standalone Tor service and Tor Browser
- Records request metadata for transparency

### Debug and transparency system

- Logs every stage of the pipeline
- Keeps stage-aware debug entries
- Supports an Explain Mode that reveals more detail instead of dumping everything all the time
- Shows DOM tree, applied styles, layout boxes, render events, and inspection output in the side panel

### Element inspection

- Every rendered box is tracked in `element_map`
- Clicking the canvas finds the topmost matching rendered element
- Inspection output includes:
  - tag
  - text
  - styles
  - layout bounds
  - `WHY` explanations for style and layout decisions

### Overlay visualization

- Press `o` to toggle rectangles around all rendered elements
- Selected elements get their own highlight border
- Previous selection is cleared automatically when a new element is selected

### Explanation system

- Each node stores short explanations for:
  - styles
  - layout
- These explanations are surfaced when inspecting an element
- Example:
  - `Color applied from inline style.`
  - `Placed below previous element due to vertical block layout.`

### Timeline / step rendering

- Lucid can present the engine as a staged system instead of a single final render
- Stages:
  - `PARSE`
  - `STYLE`
  - `LAYOUT`
  - `RENDER`
- Press `n` to move through stages
- Explain Mode makes stage processing more visible and slightly slower on purpose

### Browser wrapper window

- Includes an `Open Browser` button in the main engine window
- Opens a separate Tkinter browser window built on top of the same Lucid pipeline
- Provides:
  - URL/search input
  - `Go`
  - `Back`
  - `Forward`
- Treats non-URL input as a Google search query
- Reuses the existing fetch → parse → layout → render flow instead of maintaining a separate browser implementation
- Maintains simple single-window history state

## Architecture

Lucid is split into a handful of modules, each small enough to understand on its own.

### `engine/parser`

The parser is where raw HTML turns into a DOM-like tree.

Important pieces:

- `Node`
  - stores `tag`, `text`, `children`, `styles`, `layout`, and `why`
- `HTMLParser`
  - tokenizes the input
  - strips out script/style blocks first
  - walks the markup with a stack
  - attaches inline styles directly to nodes
  - records style explanations

The parser is intentionally strict about the world it understands and relaxed about everything else. Supported tags become nodes. Unsupported tags are skipped. The result is a small tree that the rest of the engine can actually reason about.

### `engine/layout`

The layout module turns DOM nodes into positioned rectangles.

Important pieces:

- `LayoutEngine.compute(...)`
  - walks the DOM tree recursively
  - calculates inset content boxes
  - stacks children vertically
  - estimates text height from character count and font size
  - stores final layout values on each node
  - records short layout explanations

There is no CSS formatting context here, no inline layout model, no flexbox, no grid. Just nested boxes in a vertical flow. That simplicity is deliberate.

### `engine/renderer`

The renderer paints the laid-out tree onto the Tkinter canvas.

Important pieces:

- `RenderedElement`
  - keeps a DOM node reference and its drawn bounds
- `Renderer`
  - draws rectangles
  - draws text
  - maintains `element_map`
  - performs hit-testing for clicks
  - handles overlays
  - handles selected-element highlighting
  - supports stage-based rendering and Explain Mode flashes

This is the first place where Lucid stops being abstract and becomes something you can click on.

### `engine/network`

The network module is intentionally narrow.

Important pieces:

- `NetworkClient.fetch(url)`
  - normalizes the URL
  - routes the request through SOCKS5
  - tries local Tor ports
  - returns response HTML
  - records request metadata:
    - requested URL
    - proxy used
    - response size
    - request time

This keeps the networking side visible without turning the project into an HTTP client framework.

### `engine/debug`

The debug module is the transparency backbone.

Important pieces:

- `DebugEntry`
  - stores the step name, message, detail level, and stage
- `DebugInspector`
  - records logs
  - records detailed tree dumps
  - filters output based on Explain Mode and current stage
  - renders everything back into the debug panel

Lucid's debug system is not just logging. It is part of how the engine is supposed to be experienced.

### `engine/app`

The app module is the Tkinter shell.

It is responsible for:

- building the main engine window
- creating the scrollable canvas
- creating the debug panel
- handling key bindings
- handling canvas clicks
- stepping through the timeline
- toggling overlays and Explain Mode
- pushing selected element data into the debug system
- opening the lightweight browser wrapper window

### `engine/browser_window`

This module is a thin browser interface that sits on top of the core engine.

It is responsible for:

- opening a separate `Toplevel` window
- rendering a top bar with navigation controls
- converting search text into a DuckDuckGo query URL
- maintaining a small history stack and current history index
- reusing `NetworkClient`, `HTMLParser`, `LayoutEngine`, and `Renderer`
- rendering fetched pages into its own scrollable canvas

It does not replace the main engine window. It uses the same engine underneath and adds a minimal browser-style wrapper around it.

### `main.py`

`main.py` is the top-level orchestrator.

It glues the whole system together:

1. ask for a URL
2. fetch HTML through Tor
3. parse HTML into a DOM
4. count and report styles
5. compute layout
6. boot the Tkinter app
7. hand the tree and debug state to the UI

If something fails, Lucid builds a fallback error document and still renders it. That way the engine stays inspectable even in error conditions.

## Rendering Pipeline

Lucid's pipeline is direct and readable.

### 1. Fetch

The network layer receives a URL, normalizes it if needed, and sends the request through a SOCKS5 proxy.

What gets recorded:

- requested URL
- proxy used
- response size
- request time

### 2. Parse

The parser tokenizes HTML and walks it with a stack.

What comes out:

- a DOM tree made of `Node` objects
- text attached to supported elements
- inline styles attached during node creation

### 3. Style

Style in Lucid is currently just inline style extraction.

What happens:

- `style="..."` is parsed
- supported properties are copied into `node.styles`
- short explanations are recorded in `node.why["styles"]`

### 4. Layout

The layout engine recursively computes boxes.

What happens:

- each node gets a position and size
- children are placed below earlier siblings
- text affects height
- tag-specific bonuses slightly change final height
- layout explanations are recorded in `node.why["layout"]`

### 5. Render

The renderer paints the tree.

What happens:

- element rectangles are drawn
- text is drawn for nodes that have text content
- every rendered element is added to `element_map`
- overlays and highlights are applied on a separate visual layer

At that point the output becomes interactive: click detection, inspection, overlays, and explainability all operate on the rendered result.

### Browser wrapper flow

The browser window does not introduce a second rendering engine.

Its navigation flow is:

1. read the input field
2. decide whether the input is a URL or a search query
3. fetch through the same Tor-aware network client
4. parse with the same DOM parser
5. compute layout with the same layout engine
6. render into its own canvas
7. store the target in browser history

## Educational Angle

Lucid is useful precisely because it does not try to hide the machinery.

If you want to understand how browsers work at a system level, the hard part is usually not finding high-level explanations. The hard part is seeing how individual stages connect in practice:

- raw response text becomes structured nodes
- styles get attached to those nodes
- layout turns structure into geometry
- rendering turns geometry into pixels
- interaction depends on tracking what was actually drawn

Lucid makes those transitions explicit. You can inspect a box on screen and trace it back to:

- the DOM node that produced it
- the styles attached to it
- the layout values assigned to it
- the reasons those values were chosen

That makes it a good tool for learning browser concepts without jumping straight into a production-grade engine codebase.

## How to Run

### Requirements

- Python 3.10+ recommended
- Windows, macOS, or Linux with Tkinter available
- Tor service on `127.0.0.1:9050` or Tor Browser on `127.0.0.1:9150`

### Install dependencies

```bash
pip install -r requirements.txt
```

### Start Tor

If you want a Tor service on `127.0.0.1:9050`, run standalone Tor.

If you are using Tor Browser:

1. open Tor Browser
2. click `Connect`
3. leave it running

Tor Browser commonly exposes SOCKS on `127.0.0.1:9150`, and Lucid will try that automatically if `9050` is not available.

### Run the engine

```bash
python main.py
```

Then enter a URL when prompted. Bare domains are accepted, but using a full URL is clearer:

```text
https://example.com
```

### Open the browser wrapper

After the main engine window opens:

1. click `Open Browser`
2. type either:
   - a full URL like `https://example.com`
   - a search phrase like `browser rendering engine`
3. press `Go`

If the input is not a full URL, Lucid automatically converts it into a Google search URL.

## Controls / Usage

### Mouse

- Left click on an element to inspect it
- Use the scrollbar in the render panel to move through tall pages

Inspection shows:

- tag
- text
- styles
- layout bounds
- WHY explanations

### Keyboard

- `o`
  - toggle overlay rectangles for all elements
- `e`
  - toggle Explain Mode
- `n`
  - step through the pipeline timeline:
    - parse
    - style
    - layout
    - render

### Browser window controls

- `Open Browser`
  - opens a separate Lucid Browser window
- `Go`
  - loads the typed URL or search query
- `Back`
  - loads the previous history entry
- `Forward`
  - loads the next history entry

### What Explain Mode does

When Explain Mode is enabled:

- the debug panel shows detailed logs
- layout/render stages become more visibly procedural
- elements are briefly highlighted during processing
- rendering is intentionally a little slower so you can follow it

## Limitations

Lucid is intentionally incomplete.

- No JavaScript engine
- No DOM mutation runtime
- No external stylesheet support
- No real CSS cascade
- No advanced layout model
- No event system beyond canvas hit-testing
- No full HTML parser
- No production browser behaviors like tabs, forms, or script execution
- Browser wrapper history is intentionally minimal and single-window only

This is not a full browser and it is not pretending to be one.

## Future Improvements

There is plenty of room to grow this into something deeper:

- support more HTML tags
- add text nodes as first-class DOM objects
- introduce a real block/inline layout split
- add a tiny CSS cascade model
- support external stylesheets
- add hover inspection
- add a network request history panel
- show layout tree and DOM tree side by side
- record per-stage snapshots for timeline replay
- add export/import of debug sessions
- move from “render current state” to “replay how current state was built”
- support better browser window features without bloating the engine core

## Author

I Arjun Singh, built Lucid as a hands-on way to study browser internals without disappearing into a massive engine codebase on day one. It is opinionated, stripped down, and intentionally transparent. The whole point is to make the system readable enough that you can follow the chain from network input to rendered output and understand what happened at each step.
