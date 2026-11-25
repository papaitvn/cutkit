#!/usr/bin/env bash
# Cutkit setup – run once per machine (and again after a plugin update).
#
#   bash scripts/setup.sh                 # check prerequisites, .venv, npm ci, clone vendor repos
#   bash scripts/setup.sh --with-media    # also download the demo/preview media from the GitHub Release
#   bash scripts/setup.sh --no-vendor     # skip cloning the third-party reference repos
#   bash scripts/setup.sh --check         # only check prerequisites
#   bash scripts/setup.sh --agents claude,codex,agy   # which agents get a skill link (default: all detected; "none" = skip)
#
# Skill links (idempotent; an existing real folder is never overwritten):
#   claude → ~/.claude/skills/cutkit   (skipped when Cutkit is installed as a Claude Code plugin)
#   codex, agy (Antigravity) → ~/.agents/skills/cutkit
#
# Environment:
#   CUTKIT_HOME    your workspace for videos and client brands (default ~/Cutkit)
#   CUTKIT_VENDOR  where third-party reference repos live (default <cutkit>/vendor)
#   CUTKIT_REPO    GitHub repo for --with-media (default papaitvn/cutkit)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CUTKIT_HOME="${CUTKIT_HOME:-$HOME/Cutkit}"
CUTKIT_VENDOR="${CUTKIT_VENDOR:-$ROOT/vendor}"
CUTKIT_REPO="${CUTKIT_REPO:-papaitvn/cutkit}"
MEDIA_TAG="${CUTKIT_MEDIA_TAG:-v0.1.0}"

# Third-party reference repos, pinned (name|url|commit). Read-only references; never committed to cutkit.
VENDOR_REPOS=(
  "gl-transitions|https://github.com/gl-transitions/gl-transitions.git|13c34c2affec7e968b27c79a2861a347abc58053"
)
REMOTION_TEMPLATES=(doc-concrete-short brand-film-wide)
MEDIA_ZIPS=(cutkit-demos.zip cutkit-hero.zip cutkit-demo-assets.zip)

WITH_MEDIA=0; NO_VENDOR=0; CHECK_ONLY=0; AGENTS="auto"
while [ $# -gt 0 ]; do
  case "$1" in
    --with-media) WITH_MEDIA=1 ;;
    --no-vendor) NO_VENDOR=1 ;;
    --check) CHECK_ONLY=1 ;;
    --agents) shift; AGENTS="${1:-}" ;;
    --agents=*) AGENTS="${1#--agents=}" ;;
    -h|--help) sed -n '2,17p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1 (see --help)" >&2; exit 2 ;;
  esac
  shift
done

ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
bad()  { printf '  \033[31m✗\033[0m %s\n' "$*"; MISSING=$((MISSING + 1)); }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }
MISSING=0

case "$(uname -s)" in
  Darwin) HINT_NODE="brew install node@22"; HINT_PY="brew install python@3.12"; HINT_FF="brew install ffmpeg"; HINT_CHROME="install Google Chrome from https://www.google.com/chrome/" ;;
  *) HINT_NODE="install Node 22 LTS (https://nodejs.org or nvm)"; HINT_PY="sudo apt install python3 python3-venv"; HINT_FF="sudo apt install ffmpeg"; HINT_CHROME="sudo apt install chromium (or Google Chrome)" ;;
esac

step "1. Prerequisites"
if command -v node >/dev/null 2>&1; then
  NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
  if [ "$NODE_MAJOR" -ge 22 ]; then ok "Node $(node -v)"; else bad "Node $(node -v) is too old – need ≥ 22 ($HINT_NODE)"; fi
else bad "Node not found – need ≥ 22 ($HINT_NODE)"; fi
command -v npm >/dev/null 2>&1 && ok "npm $(npm -v)" || bad "npm not found (comes with Node)"

PY=""
for cand in python3 python3.13 python3.12 python3.11 python3.10; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    PY="$(command -v "$cand")"; break
  fi
done
if [ -n "$PY" ]; then ok "Python $("$PY" -c 'import platform; print(platform.python_version())') ($PY)"; else bad "Python ≥ 3.10 not found ($HINT_PY)"; fi

for t in ffmpeg ffprobe; do
  command -v "$t" >/dev/null 2>&1 && ok "$t $("$t" -version 2>/dev/null | head -1 | awk '{print $3}')" || bad "$t not found ($HINT_FF)"
done

CHROME=""
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "/Applications/Chromium.app/Contents/MacOS/Chromium" \
         google-chrome google-chrome-stable chromium chromium-browser; do
  if [ -x "$c" ] || command -v "$c" >/dev/null 2>&1; then CHROME="$c"; break; fi
done
if [ -n "$CHROME" ]; then ok "Chrome/Chromium: $CHROME"; else bad "Chrome or Chromium not found – HyperFrames needs it ($HINT_CHROME)"; fi
command -v git >/dev/null 2>&1 && ok "git" || bad "git not found"

if [ "$MISSING" -gt 0 ]; then
  printf '\n\033[31m%s missing prerequisite(s). Install them, then run this script again.\033[0m\n' "$MISSING"
  exit 1
fi
[ "$CHECK_ONLY" -eq 1 ] && { echo; echo "All prerequisites found."; exit 0; }

step "2. Python environment (.venv)"
if [ ! -x "$ROOT/.venv/bin/python" ]; then "$PY" -m venv "$ROOT/.venv"; fi
"$ROOT/.venv/bin/python" -m pip install -q --upgrade pip
"$ROOT/.venv/bin/python" -m pip install -q -r "$ROOT/requirements.txt"
ok ".venv ready ($("$ROOT/.venv/bin/python" -V))"

step "3. Node packages (npm ci)"
(cd "$ROOT" && npm ci --no-audit --no-fund --loglevel=error) && ok "root (hyperframes)"
for t in "${REMOTION_TEMPLATES[@]}"; do
  (cd "$ROOT/templates/$t" && npm ci --no-audit --no-fund --loglevel=error) && ok "templates/$t (Remotion)"
done

step "4. Third-party reference repos → $CUTKIT_VENDOR"
if [ "$NO_VENDOR" -eq 1 ]; then
  warn "skipped (--no-vendor)"
else
  mkdir -p "$CUTKIT_VENDOR"
  for entry in "${VENDOR_REPOS[@]}"; do
    IFS='|' read -r name url sha <<<"$entry"
    dir="$CUTKIT_VENDOR/$name"
    if [ -d "$dir/.git" ] && [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null)" = "$sha" ]; then
      ok "$name @ ${sha:0:12} (already there)"; continue
    fi
    mkdir -p "$dir"
    git -C "$dir" init -q 2>/dev/null || true
    git -C "$dir" remote remove origin 2>/dev/null || true
    git -C "$dir" remote add origin "$url"
    if git -C "$dir" fetch -q --depth 1 origin "$sha" && git -C "$dir" checkout -q --detach FETCH_HEAD; then
      ok "$name @ ${sha:0:12}"
    else
      warn "$name: could not fetch pinned commit $sha from $url (optional reference – Cutkit still works)"
    fi
  done
fi

if [ "$WITH_MEDIA" -eq 1 ]; then
  step "5. Demo and preview media (GitHub Release $MEDIA_TAG of $CUTKIT_REPO)"
  if ! command -v gh >/dev/null 2>&1; then
    warn "GitHub CLI (gh) not found – install it (https://cli.github.com), run 'gh auth login', then re-run with --with-media"
  else
    DL="$ROOT/dist/media-$MEDIA_TAG"; mkdir -p "$DL"
    for z in "${MEDIA_ZIPS[@]}"; do
      if gh release download "$MEDIA_TAG" -R "$CUTKIT_REPO" -p "$z" -D "$DL" --clobber; then
        (cd "$ROOT" && unzip -q -o "$DL/$z") && ok "$z"
      else
        warn "$z: download failed (do you have access to $CUTKIT_REPO? run 'gh auth status')"
      fi
    done
  fi
fi

step "Agent skill links"
if [ "$AGENTS" = "auto" ]; then
  AGENTS=""
  { command -v claude >/dev/null 2>&1 || [ -d "$HOME/.claude" ]; } && AGENTS="$AGENTS,claude"
  { command -v codex >/dev/null 2>&1 || [ -d "$HOME/.codex" ]; } && AGENTS="$AGENTS,codex"
  { command -v agy >/dev/null 2>&1 || [ -d "$HOME/.antigravity" ] || [ -d "$HOME/.gemini/antigravity" ]; } && AGENTS="$AGENTS,agy"
  AGENTS="${AGENTS#,}"
fi
link_skill() {  # <agent label> <link path>
  local label="$1" link="$2"
  mkdir -p "$(dirname "$link")"
  if [ -L "$link" ]; then
    if [ "$(cd "$link" 2>/dev/null && pwd -P)" = "$(cd "$ROOT" && pwd -P)" ]; then ok "$label: $link (already linked)"; return; fi
    ln -sfn "$ROOT" "$link" && ok "$label: $link → $ROOT (updated link)"
  elif [ -e "$link" ]; then
    warn "$label: $link exists and is not a symlink – left untouched"
  else
    ln -s "$ROOT" "$link" && ok "$label: $link → $ROOT"
  fi
}
LINKED_AGENTS_DIR=0
if [ -z "$AGENTS" ] || [ "$AGENTS" = "none" ]; then
  warn "no agent selected (use --agents claude,codex,agy)"
else
  IFS=',' read -r -a AGENT_LIST <<<"$AGENTS"
  for a in "${AGENT_LIST[@]}"; do
    case "$a" in
      claude)
        case "$ROOT" in
          "$HOME/.claude/plugins/"*) ok "claude: installed as a Claude Code plugin – no link needed" ;;
          *) link_skill "claude" "$HOME/.claude/skills/cutkit" ;;
        esac ;;
      codex|agy|antigravity)
        if [ "$LINKED_AGENTS_DIR" -eq 0 ]; then link_skill "codex/antigravity" "$HOME/.agents/skills/cutkit"; LINKED_AGENTS_DIR=1; fi
        # the commands ($cutkit-setup in Codex, /cutkit-setup in Antigravity): one skill folder each, generated by gen_commands.py
        case "$a" in codex) CMD_AGENT=codex ;; *) CMD_AGENT=antigravity ;; esac
        PYC="$ROOT/.venv/bin/python"; [ -x "$PYC" ] || PYC=python3
        "$PYC" -I "$ROOT/scripts/gen_commands.py" install --agent "$CMD_AGENT" || warn "$CMD_AGENT: commands not installed" ;;
      *) warn "unknown agent '$a' (expected claude, codex, agy)" ;;
    esac
  done
fi

step "Workspace"
mkdir -p "$CUTKIT_HOME/work" "$CUTKIT_HOME/brands"
ok "videos → $CUTKIT_HOME/work, client brands → $CUTKIT_HOME/brands"
if [ ! -f "$CUTKIT_HOME/.env.local" ]; then
  cp "$ROOT/.env.example" "$CUTKIT_HOME/.env.local"
  warn "add your ElevenLabs key to $CUTKIT_HOME/.env.local (ELEVENLABS_API_KEY=…) for voice-over and transcripts"
fi

cat <<EOF

Done. Next step:
  1. Open Claude Code in any folder:   claude
  2. Say one sentence, for example:
       "Dùng cutkit dựng short 45 giây từ thư mục ~/Videos/cong-trinh cho thương hiệu _demo"
       "Use cutkit to make a 45-second vertical short from ~/Videos/site-visit"
EOF
