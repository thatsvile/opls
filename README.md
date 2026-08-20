# opls

A minimal tabbed terminal text editor built with [Textual](https://textual.textualize.io/). It aims to sit between something as sparse as nano and a full IDE: open files from the shell, browse a directory, edit in tabs, then get out of the way.

opls uses your terminal’s 16-color palette (works well with tools like pywal16 and terminals such as foot). There is no in-app theme picker.

## Features

- Tabbed editing with dirty markers and clickable close controls on each tab
- Flat file browser (one directory at a time; enter a folder to replace the listing)
- Zen / focus mode that hides the sidebar for easier terminal text selection and copying
- Configurable keybindings and editor preferences via TOML
- Find and go-to-line prompts
- UTF-8 open/save with unsaved-buffer confirmations on quit and close
- ANSI-colored UI chrome (footer keys, scrollbars, selection) aimed at terminal color schemes
- Optional one-file binary build via PyInstaller

## Requirements

- Python 3.11 or newer
- A terminal that supports common ANSI colors and mouse input (recommended)

Runtime dependency: `textual>=2.0`

## Install (development / from source)

```bash
git clone <your-repo-url> opls
cd opls
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional build tooling (for the standalone binary):

```bash
pip install -e ".[build]"
```

Run:

```bash
opls
opls README.md
opls . notes.txt another.py
```

You can also run the package module:

```bash
python -m opls path/to/file
```

### Use as `$EDITOR`

```bash
export EDITOR=opls
# or the absolute path to a built binary:
# export EDITOR=/path/to/dist/opls
```

## Command line

```
opls [options] [paths ...]
```

| Argument / option | Description |
| ----------------- | ----------- |
| `paths` | Files to open as tabs. Directory arguments set the file browser root. |
| `--config PATH` | Use a specific config file instead of the default. |
| `--version` | Print version and exit. |
| `-h`, `--help` | Show help. |

Examples:

```bash
opls                         # browser at cwd, empty untitled buffer
opls main.py                 # open a file (browser rooted at its parent)
opls ~/projects              # browser rooted at that directory
opls . a.txt b.txt           # root at cwd, open two files
opls --config ./my.toml x.py
```

Non-existent file paths open as new buffers bound to that path (saved on first write).

## Configuration

Default config path:

```text
~/.config/opls/config.toml
```

If `XDG_CONFIG_HOME` is set:

```text
$XDG_CONFIG_HOME/opls/config.toml
```

On first launch, opls creates the file with documented defaults. Override the path with `--config`.

### `[editor]`

| Key | Type | Default | Meaning |
| --- | ---- | ------- | ------- |
| `show_hidden` | bool | `false` | Start with dotfiles visible in the browser. |
| `show_line_numbers` | bool | `true` | Show line numbers in the editor. |
| `soft_wrap` | bool | `false` | Soft-wrap long lines. |
| `zen_on_start` | bool | `false` | Hide the sidebar when the app starts. |
| `sidebar_width` | int | `28` | Sidebar width in cells (minimum 12). |
| `tab_behavior` | string | `"indent"` | `"indent"` inserts indent; `"focus"` moves focus. |

### `[bindings]`

Keys use Textual chord syntax (`ctrl+s`, `ctrl+shift+s`, `f11`, etc.). Multiple chords for one action can be comma-separated (`"ctrl+s,super+s"`).

Only known action names are applied; unknown keys in the file are ignored. Missing actions fall back to built-in defaults.

| Action | Default | Description |
| ------ | ------- | ----------- |
| `save` | `ctrl+s` | Save current buffer (prompts for path if untitled). |
| `save_as` | `ctrl+shift+s` | Save as a new path. |
| `quit` | `ctrl+q` | Quit (confirms if buffers are modified). |
| `new_file` | `ctrl+n` | New untitled tab. |
| `close_tab` | `ctrl+w` | Close current tab. |
| `next_tab` | `ctrl+tab` | Next tab. |
| `prev_tab` | `ctrl+shift+tab` | Previous tab. |
| `zen` | `f11` | Toggle zen mode (hide sidebar). |
| `toggle_sidebar` | `ctrl+b` | Same as zen (hide/show sidebar). |
| `focus_tree` | `ctrl+shift+e` | Focus the file browser (exits zen if needed). |
| `focus_editor` | `ctrl+e` | Focus the active editor. |
| `find` | `ctrl+f` | Find text in the current buffer. |
| `goto_line` | `ctrl+g` | Jump to a line number. |
| `help` | `f1` | Show current bindings and config path. |

Example snippet:

```toml
[editor]
soft_wrap = true
sidebar_width = 32

[bindings]
save = "ctrl+s,super+s"
quit = "ctrl+q"
zen = "f11"
```

## File browser

The left pane lists **one directory at a time** (not a nested expandable tree).

- Select a directory to open it (listing is replaced).
- Select `↑ ..` to move to the parent directory.
- Select a file to open it in a tab (or focus an existing tab for that path).
- Press `.` while the browser is focused to toggle hidden files and directories (names starting with `.`).
- Mouse hover does not chase a highlight (avoids expensive full-list repaints); use keys or click to select.

## Tabs and zen mode

- Each tab shows the buffer name, a dirty marker when modified, and a close control (`×` on the right). Click the name to activate; click `×` to close.
- **Zen mode** (`F11` / `Ctrl+B` by default) hides the sidebar so the editor can use the full width. This makes mouse selection and copy from the terminal more reliable.

## Colors and theming

opls is intended to inherit your terminal palette. It enables ANSI color mode and styles chrome (footer hotkeys, scrollbars, selection) with ANSI color names rather than a built-in theme gallery.

For best results, set your terminal colors the way you normally do (for example pywal16 writing into foot). Restart or reload the terminal colors if the UI looks wrong after a wallpaper/color change.

## Build a standalone binary

A PyInstaller one-file build is provided.

```bash
python3 -m venv .venv
source .venv/bin/activate
./scripts/build-binary.sh
```

Output:

```text
dist/opls
```

The script installs the project with the `build` extra (including PyInstaller) into the active environment, then runs `opls.spec`.

Notes:

- A virtualenv is recommended for building. On many systems, installing into the system Python is blocked.
- The finished binary under `dist/` does not require a virtualenv to run.
- Rebuild after pulling changes if you distribute the binary.

Copy or symlink `dist/opls` somewhere on your `PATH` if you want a global command without installing the package editable.

## Project layout

```text
opls/
  pyproject.toml          # package metadata and dependencies
  opls.spec               # PyInstaller spec
  scripts/build-binary.sh # one-file binary build
  src/opls/
    app.py                # Textual application
    cli.py                # argument parsing / entry
    config.py             # XDG config load/create
    documents.py          # open buffers
    widgets/              # file browser, tab bar
  tests/                  # unit tests
```

## Development

```bash
source .venv/bin/activate
pip install -e .
python -m unittest discover -s tests -v
```

## Limitations (current)

- UTF-8 text files only (binary / other encodings are rejected or may fail clearly)
- No multi-cursor, LSP, project-wide search, or split panes
- Find is a simple forward search prompt (not a full search UI)
- Large files may be slow; the editor is aimed at normal source and config sizes

## License

Add a license file if/when you publish the project.
