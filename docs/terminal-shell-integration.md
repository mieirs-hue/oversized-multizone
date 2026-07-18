# Terminal Shell Integration

Visual Studio Code has the ability to integrate with common shells, allowing the terminal to understand more about what's actually happening inside the shell. This additional information enables useful features such as working directory detection and command detection, decorations, and navigation.

Supported shells:

- Linux/macOS: bash, fish, pwsh, zsh
- Windows: Git Bash, pwsh

## Installation

### Automatic script injection

By default, the shell integration script should automatically activate on supported shells launched from VS Code. This is done by injecting arguments and/or environment variables when the shell session launches. This automatic injection can be disabled by setting `terminal.integrated.shellIntegration.enabled` to `false`.

This standard method may not work for advanced use cases like sub-shells, regular `ssh` sessions (when not using Remote - SSH), or complex shell setups. In those cases, use manual installation.

> Note: Automatic injection may not work on older shell versions. For example, older fish versions may not support `$XDG_DATA_DIRS`, which injection relies on.

> Windows note: VS Code shell integration requires permission to run PowerShell scripts. If you have exclusive use of your user account, consider running:

```powershell
if ((Get-ExecutionPolicy -Scope LocalMachine) -eq 'Undefined' -and (Get-ExecutionPolicy -Scope CurrentUser) -eq 'Undefined') {
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
}
```

### Manual installation

To manually install shell integration, the VS Code shell integration script needs to run during shell initialization. It is recommended to set `terminal.integrated.shellIntegration.enabled` to `false` when using manual install.

> Tip: When using Insiders build, replace `code` with `code-insiders` in commands.

#### bash

Add to `~/.bashrc`:

```bash
[[ "$TERM_PROGRAM" == "vscode" ]] && . "$(code --locate-shell-integration-path bash)"
```

#### fish

Add to `config.fish`:

```fish
string match -q "$TERM_PROGRAM" "vscode"
and . (code --locate-shell-integration-path fish)
```

#### pwsh

Add to your PowerShell profile:

```powershell
if ($env:TERM_PROGRAM -eq "vscode") { . "$(code --locate-shell-integration-path pwsh)" }
```

#### zsh

Add to `~/.zshrc`:

```zsh
[[ "$TERM_PROGRAM" == "vscode" ]] && . "$(code --locate-shell-integration-path zsh)"
```

#### Git Bash

Add to `~/.bashrc`:

```bash
[[ "$TERM_PROGRAM" == "vscode" ]] && . "$(code --locate-shell-integration-path bash)"
```

### Portability versus performance

The cross-platform approach above works if `code` is in `$PATH`, but it starts Node.js to fetch the script path and can add a small shell startup delay. To reduce delay, resolve and inline the path ahead of time.

```bash
# Output the executable's path first:
code --locate-shell-integration-path bash

# Add the result to your shell init script:
[[ "$TERM_PROGRAM" == "vscode" ]] && . "/path/to/shell/integration/script.sh"
```

## Shell integration quality

When shell integration is active, VS Code reports a quality level:

- None: No shell integration is active.
- Rich: Shell integration is active and command detection works ideally.
- Basic: Shell integration is active, but command detection may be limited (for example, command location is detected but exit status may not be).
