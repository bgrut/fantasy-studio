#!/bin/bash
# Fantasy Studio — first-run engine setup for macOS and Linux (2026-12-30).
#
# The same steps as engine-setup.ps1 does on Windows, run by the desktop app's
# setup window (never piped from the web). It installs everything the studio
# needs into the user's own profile, with nothing assumed on the machine but
# curl and tar:
#
#   1. uv (Astral's single-file Python manager), pinned and SHA-256 checked
#   2. a private Python 3.12
#   3. the engine for this exact app version (backend + built UI), from the
#      GitHub release, SHA-256 checked against the release's own checksum file
#   4. the backend's packages (the GPU stack only in "full" mode)
#   5. the 3D library and the sky HDRIs
#   6. Ollama (the local AI that reads your sentence) and its model. On macOS
#      it is installed if missing; on Linux its installer needs an
#      administrator password, so it is only used if already there.
#
# Progress is printed as   @@ <percent> <message>   lines for the window; the
# last line is   @@DONE   or   @@ERROR <message>.
#
# NOT YET RUN ON A MAC OR A LINUX MACHINE: written on Windows from the
# PowerShell original. Treat the first run as a test.
set -u

ENGINE_DIR=""; VERSION=""; MODE="game"; REPO="bgrut/fantasy-studio"
SKIP_OLLAMA=0; MODEL="gemma3:12b"; ENGINE_ZIP=""; ASSETS_FROM=""
while [ $# -gt 0 ]; do
    case "$1" in
        --engine-dir)  ENGINE_DIR="$2"; shift 2 ;;
        --version)     VERSION="$2"; shift 2 ;;
        --mode)        MODE="$2"; shift 2 ;;
        --repo)        REPO="$2"; shift 2 ;;
        --model)       MODEL="$2"; shift 2 ;;
        --engine-zip)  ENGINE_ZIP="$2"; shift 2 ;;   # a local engine zip (offline / testing) instead of the release's
        --assets-from) ASSETS_FROM="$2"; shift 2 ;;  # a folder holding a model library pack instead of the release's
        --skip-ollama) SKIP_OLLAMA=1; shift ;;
        *) echo "@@ERROR unknown option $1"; exit 1 ;;
    esac
done

step() { echo "@@ $1 $2"; }
fail() { echo "@@ERROR $1"; exit 1; }
# run a tool quietly; success is its exit code
quiet() { "$@" >/dev/null 2>&1; }

[ -n "$ENGINE_DIR" ] || fail "no --engine-dir given"
[ -n "$VERSION" ] || fail "no --version given"
case "$MODE" in game|full) ;; *) fail "mode must be game or full" ;; esac
command -v curl >/dev/null 2>&1 || fail "curl is needed and was not found"
command -v tar >/dev/null 2>&1 || fail "tar is needed and was not found"

OS="$(uname -s)"; ARCH="$(uname -m)"
case "$OS/$ARCH" in
    Darwin/arm64)              UV_TRIPLE="aarch64-apple-darwin" ;;
    Darwin/x86_64)             UV_TRIPLE="x86_64-apple-darwin" ;;
    Linux/x86_64)              UV_TRIPLE="x86_64-unknown-linux-gnu" ;;
    Linux/aarch64|Linux/arm64) UV_TRIPLE="aarch64-unknown-linux-gnu" ;;
    *) fail "this computer ($OS $ARCH) is not supported yet" ;;
esac
UV_VERSION="0.6.14"
UV_URL="https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-$UV_TRIPLE.tar.gz"

sha256_of() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print tolower($1)}'
    else shasum -a 256 "$1" | awk '{print tolower($1)}'; fi
}
# get_checked <url> <out> [<sha url>]: download, and check against the published hash
get_checked() {
    curl -fsSL --retry 3 -o "$2" "$1" || fail "could not download $(basename "$1")"
    if [ -n "${3:-}" ]; then
        local want got
        want="$(curl -fsSL --retry 3 "$3" | awk 'NR==1{print tolower($1)}')" || fail "could not download the checksum for $(basename "$1")"
        got="$(sha256_of "$2")"
        if [ -z "$want" ] || [ "$want" != "$got" ]; then
            rm -f "$2"
            fail "checksum mismatch for $(basename "$1") (expected $want, got $got)"
        fi
    fi
}

mkdir -p "$ENGINE_DIR" || fail "could not create $ENGINE_DIR"
TMP="$ENGINE_DIR/_download"
mkdir -p "$TMP" "$ENGINE_DIR/tools"

# 1. uv
UV="$ENGINE_DIR/tools/uv"
if [ ! -x "$UV" ]; then
    step 3 "Downloading the Python manager (uv)"
    get_checked "$UV_URL" "$TMP/uv.tar.gz" "$UV_URL.sha256"
    # the archive holds one folder, uv-<triple>/, with uv and uvx in it
    tar -xzf "$TMP/uv.tar.gz" -C "$ENGINE_DIR/tools" --strip-components=1 || fail "uv did not unpack"
    chmod +x "$UV" 2>/dev/null
fi
[ -x "$UV" ] || fail "uv did not unpack"

# 2. a private Python (before the engine, so it can do the unpacking: Linux
#    machines do not all have unzip)
step 6 "Installing a private Python 3.12"
export UV_PYTHON_INSTALL_DIR="$ENGINE_DIR/python"
export UV_PYTHON_PREFERENCE="only-managed"
quiet "$UV" python install 3.12 || fail "Python install failed"
BASE_PY="$("$UV" python find 3.12 2>/dev/null)"
[ -n "$BASE_PY" ] && [ -x "$BASE_PY" ] || fail "the private Python was not found after install"

# 3. the engine for this version
APP="$ENGINE_DIR/app"
STAMP="$APP/.version"
KEEPS="backend/renders backend/data backend/.env"
if [ ! -f "$STAMP" ] || [ "$(tr -d '[:space:]' < "$STAMP")" != "$VERSION" ]; then
    step 12 "Downloading Fantasy Studio $VERSION"
    EZ="$TMP/engine.zip"
    if [ -n "$ENGINE_ZIP" ]; then
        cp -f "$ENGINE_ZIP" "$EZ" || fail "could not read $ENGINE_ZIP"
    else
        NAME="fantasy-studio-engine-v$VERSION.zip"
        BASE="https://github.com/$REPO/releases/download/v$VERSION"
        get_checked "$BASE/$NAME" "$EZ" "$BASE/$NAME.sha256"
    fi
    step 18 "Unpacking"
    if [ -d "$APP" ]; then
        # keep the user's own work (games, renders, settings) across an update
        for keep in $KEEPS; do
            # (what an interrupted update already set aside is the user's; it is not replaced)
            if [ -e "$APP/$keep" ] && [ ! -e "$ENGINE_DIR/_keep/$keep" ]; then
                mkdir -p "$(dirname "$ENGINE_DIR/_keep/$keep")"
                mv "$APP/$keep" "$ENGINE_DIR/_keep/$keep" || fail "could not set aside $keep"
            fi
        done
        rm -rf "$APP"
    fi
    mkdir -p "$APP"
    "$BASE_PY" -m zipfile -e "$EZ" "$APP" >/dev/null 2>&1 || fail "the engine did not unpack"
    for keep in $KEEPS; do
        if [ -e "$ENGINE_DIR/_keep/$keep" ]; then
            rm -rf "$APP/$keep"
            mkdir -p "$(dirname "$APP/$keep")"
            mv "$ENGINE_DIR/_keep/$keep" "$APP/$keep" || fail "could not put back $keep"
        fi
    done
    printf '%s\n' "$VERSION" > "$STAMP"
fi
BACKEND="$APP/backend"
[ -f "$BACKEND/app/main.py" ] || fail "the engine is missing its backend"

# 4. the Python environment and packages
VENV="$BACKEND/venv"
PY="$VENV/bin/python"
if [ ! -x "$PY" ]; then
    step 22 "Creating the Python environment"
    quiet "$UV" venv --python 3.12 "$VENV" || fail "could not create the Python environment"
fi
step 30 "Installing the studio's packages"
quiet "$UV" pip install --python "$PY" -r "$BACKEND/requirements.txt" || fail "package install failed"
if [ "$MODE" = "full" ]; then
    step 40 "Installing the GPU stack (image and 3D generation; several GB)"
    quiet "$UV" pip install --python "$PY" -r "$BACKEND/requirements-diffusion.txt" \
        || echo "@@ 40 (the GPU stack did not install; game mode still works)"
fi

# 5. the 3D library and the skies
step 55 "Downloading the 3D model library (about 2.6 GB, first time only)"
export PYTHONUTF8=1
if [ -n "$ASSETS_FROM" ]; then
    ( cd "$APP" && quiet "$PY" "$BACKEND/tools/fetch_assets.py" --from "$ASSETS_FROM" )
else
    ( cd "$APP" && quiet "$PY" "$BACKEND/tools/fetch_assets.py" )
fi
[ $? -eq 0 ] || echo "@@ 70 (the model library will finish downloading on the next start)"
step 72 "Downloading sky lighting (about 25 MB)"
( cd "$APP" && quiet "$PY" "$BACKEND/scripts/fetch_hdris.py" )

# 6. Ollama and its model
ollama_answers() { curl -fsS --max-time 2 -o /dev/null http://127.0.0.1:11434/api/version 2>/dev/null; }
find_ollama() {
    local c
    c="$(command -v ollama 2>/dev/null)" && [ -n "$c" ] && { echo "$c"; return; }
    for c in /opt/homebrew/bin/ollama /usr/local/bin/ollama \
             /Applications/Ollama.app/Contents/Resources/ollama \
             "$HOME/Applications/Ollama.app/Contents/Resources/ollama"; do
        [ -x "$c" ] && { echo "$c"; return; }
    done
}
if [ "$SKIP_OLLAMA" -eq 0 ]; then
    OLLAMA="$(find_ollama)"
    if [ -z "$OLLAMA" ] && [ "$OS" = "Darwin" ]; then
        step 76 "Installing Ollama (the local AI that reads your sentence)"
        OZ="$TMP/Ollama-darwin.zip"
        if curl -fsSL --retry 3 -o "$OZ" "https://ollama.com/download/Ollama-darwin.zip"; then
            rm -rf "$TMP/ollama_app"; mkdir -p "$TMP/ollama_app"
            # ditto keeps the app's signature intact where unzip may not
            if ditto -x -k "$OZ" "$TMP/ollama_app" 2>/dev/null && [ -d "$TMP/ollama_app/Ollama.app" ]; then
                # only an app Apple has notarised for its developer is installed
                if spctl --assess --type execute "$TMP/ollama_app/Ollama.app" >/dev/null 2>&1; then
                    DEST="/Applications"
                    [ -w "$DEST" ] || { DEST="$HOME/Applications"; mkdir -p "$DEST"; }
                    rm -rf "$DEST/Ollama.app"
                    mv "$TMP/ollama_app/Ollama.app" "$DEST/Ollama.app" && open -g "$DEST/Ollama.app"
                    OLLAMA="$DEST/Ollama.app/Contents/Resources/ollama"
                    [ -x "$OLLAMA" ] || OLLAMA=""
                else
                    echo "@@ 78 (the Ollama download did not pass macOS's signature check and was not installed)"
                fi
            fi
        fi
    fi
    if [ -n "$OLLAMA" ]; then
        step 82 "Downloading the AI model $MODEL (about 8 GB, first time only)"
        # an installed Ollama that is not running is started; a fresh one may still be starting
        if ! ollama_answers; then
            if [ "$OS" = "Darwin" ]; then open -g -a Ollama >/dev/null 2>&1
            else ( nohup "$OLLAMA" serve >/dev/null 2>&1 & ); fi
        fi
        i=0; while [ $i -lt 30 ] && ! ollama_answers; do sleep 2; i=$((i + 1)); done
        quiet "$OLLAMA" pull "$MODEL" || echo "@@ 95 (the model will download on first use: ollama pull $MODEL)"
    elif [ "$OS" = "Darwin" ]; then
        echo "@@ 95 (Ollama could not be installed; the studio uses its built-in planner until it is)"
    else
        echo "@@ 95 (Ollama is not installed; get it from ollama.com, then run: ollama pull $MODEL. The studio uses its built-in planner until then)"
    fi
fi

rm -rf "$TMP" "$ENGINE_DIR/_keep"
printf '{ "version": "%s", "mode": "%s", "when": "%s" }\n' "$VERSION" "$MODE" "$(date +%Y-%m-%dT%H:%M:%S)" > "$ENGINE_DIR/installed.json"
step 100 "Ready"
echo "@@DONE"
