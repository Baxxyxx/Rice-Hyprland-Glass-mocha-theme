# ~/.zshrc - baxxyxx's rice
# Blocks that depend on optional programs are guarded so the shell keeps
# working when one of them is missing.

# Prompt (oh-my-posh, Glass Mocha theme)
if command -v oh-my-posh >/dev/null 2>&1; then
    config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
    posh_theme="$config_home/oh-my-posh/glass-mocha.omp.json"
    if [[ -r "$posh_theme" ]]; then
        eval "$(oh-my-posh init zsh --config "$posh_theme")"
    else
        eval "$(oh-my-posh init zsh)"
    fi
fi

# Local npm binaries
[[ -d "$HOME/.npm-global/bin" ]] && export PATH="$HOME/.npm-global/bin:$PATH"

# Random Pokemon on every shell
if command -v pokemon-colorscripts >/dev/null 2>&1; then
    pokemon-colorscripts -r --no-title
fi

# History
HISTFILE="$HOME/.zsh_history"
HISTSIZE=10000
SAVEHIST=10000
setopt HIST_IGNORE_DUPS HIST_IGNORE_SPACE SHARE_HISTORY
autoload -Uz compinit && compinit

# Flutter SDK + global Dart binaries (only if they exist)
[[ -d "$HOME/development/flutter/bin" ]] && export PATH="$HOME/development/flutter/bin:$PATH"
[[ -d "$HOME/.pub-cache/bin" ]] && export PATH="$HOME/.pub-cache/bin:$PATH"
