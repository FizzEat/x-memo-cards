#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$REPO_DIR/skills/x-memo-cards"
SKILL_NAME="x-memo-cards"

echo "==> Installing x-memo-cards Python package (editable)..."
python3 -m pip install -e "$REPO_DIR" --quiet 2>/dev/null \
  || python3 -m pip install --break-system-packages -e "$REPO_DIR" --quiet 2>/dev/null \
  || python3 -m pip install --user --break-system-packages -e "$REPO_DIR" --quiet

install_skill() {
  local target_root="$1"
  local label="$2"
  if [ -d "$(dirname "$target_root")" ] || [ -d "$target_root" ]; then
    mkdir -p "$target_root"
    rm -rf "$target_root/$SKILL_NAME"
    cp -R "$SKILL_SRC" "$target_root/$SKILL_NAME"
    echo "  [OK] Installed skill for $label -> $target_root/$SKILL_NAME"
  fi
}

echo "==> Installing Agent Skill..."
install_skill "$HOME/.gemini/config/skills" "Antigravity"
install_skill "$HOME/.claude/skills" "Claude Code"
install_skill "$HOME/.codex/skills" "Codex"

echo "==> Running environment check..."
python3 -m x_memo.cli check-env
echo ""
echo "Done! Try: x-memo render \"$REPO_DIR/examples/dario-next-ai-ui.md\" --output-dir ./out"
