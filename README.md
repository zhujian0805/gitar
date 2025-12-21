# gitar

A smart, interactive Git wrapper and helper tool.

`gitar` provides a set of high-level commands to help you keep your local branches in sync with remote repositories (`origin` and `upstream`), while also acting as a transparent wrapper for standard Git commands.

## Installation

### Using uv (Recommended for development/local usage)

1.  Clone this repository.
2.  Run commands using `uv`:
    ```bash
    uv run gitar --help
    ```
3.  To install globally using `uv`:
    ```bash
    uv tool install .
    ```

### Using pip

1.  Clone this repository.
2.  Install in editable mode:
    ```bash
    pip install -e .
    ```

## Usage

### Custom Commands

-   **`gitar`**: Alias for `gitar sync fix`. Syncs the default branch.
-   **`gitar sync [branch]`**: Shorthand for `gitar sync fix [branch]`.
-   **`gitar sync fix [branch]`**: Fetches updates and interactively helps you fix sync issues (ahead/behind) between your local branch and its remotes (`origin` and `upstream`). Handles stashing automatically if your worktree is dirty.
-   **`gitar sync check [branch]`**: Shows the ahead/behind status of your branch against remotes without modifying anything.
-   **`gitar sync all [branch]`**: Fetches all remotes and then runs `check`.
-   **`gitar sync origin`**: Fast-forwards your local mainline branch to match `origin/<mainline>`.
-   **`gitar sync upstream [branch]`**: Fast-forwards your local branch to match `upstream/<branch>`.

### Standard Git Commands

You can use `gitar` as a replacement for `git`. Any command not listed above is passed directly to git.

```bash
gitar status
gitar commit -m "WIP"
gitar checkout -b feature/cool-thing
```

## Configuration

`gitar` automatically detects:
-   The default main branch (`main`, `master`, or `origin/HEAD`).
-   The presence of an `upstream` remote.