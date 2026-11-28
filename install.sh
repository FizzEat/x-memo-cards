#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS=("x-memo-cards" "cinema-interview-poster")

echo "==> Installing Python CLIs (x-memo + cinema-poster)..."
python3 -m pip install --no-build-isolation -e "$REPO_DIR" --quiet 2>/dev/null \
  || python3 -m pip install --no-build-isolation --break-system-packages -e "$REPO_DIR" --quiet 2>/dev/null \
  || python3 -m pip install --break-system-packages -e "$REPO_DIR" --quiet 2>/dev/null \
  || python3 -m pip install --user --break-system-packages -e "$REPO_DIR" --quiet

install_skills_for() {
  local target_root="$1"
  local label="$2"
  if [ -d "$(dirname "$target_root")" ] || [ -d "$target_root" ]; then
    mkdir -p "$target_root"
    for skill in "${SKILLS[@]}"; do
      rm -rf "$target_root/$skill"
      cp -R "$REPO_DIR/skills/$skill" "$target_root/$skill"
      echo "  [OK] $label -> $target_root/$skill"
    done
  fi
}

echo "==> Installing Agent Skills (x-memo-cards + cinema-interview-poster)..."
install_skills_for "$HOME/.gemini/config/skills" "Antigravity"
install_skills_for "$HOME/.codex/skills" "Codex"
install_skills_for "$HOME/.claude/skills" "Claude Code"

echo "==> Running environment checks..."
python3 -m x_memo.cli check-env
python3 -m cinema_poster.cli check-env
echo ""
echo "Done! Both CLIs & Skills are installed:"
echo "  1) x-memo render \"$REPO_DIR/examples/dario-next-ai-ui.md\" --output-dir ./out"
echo "  2) cinema-poster render \"$REPO_DIR/examples/cinema/rick-rubin-darkroom.json\" --output-dir ./out"
