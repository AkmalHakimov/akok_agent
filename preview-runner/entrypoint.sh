#!/usr/bin/env sh
set -eu

WORKSPACE="${WORKSPACE_DIR:-/workspace}"
PORT="${PORT:-3000}"

if [ -f "$WORKSPACE/frontend/package.json" ]; then
  APP_DIR="$WORKSPACE/frontend"
elif [ -f "$WORKSPACE/package.json" ]; then
  APP_DIR="$WORKSPACE"
else
  echo "No package.json found in $WORKSPACE or $WORKSPACE/frontend" >&2
  exit 1
fi

cd "$APP_DIR"

echo "[preview-runner] app dir: $APP_DIR"
echo "[preview-runner] starting production preview on port $PORT"

if [ ! -d node_modules ]; then
  echo "[preview-runner] node_modules not found, installing dependencies"
  if [ -f package-lock.json ]; then
    npm ci --no-audit --no-fund
  else
    npm install --no-audit --no-fund
  fi
else
  echo "[preview-runner] using existing node_modules"
fi

if [ ! -f package.json ]; then
  echo "[preview-runner] package.json not found in $APP_DIR" >&2
  exit 1
fi

if [ -d app ] && [ ! -f app/layout.tsx ]; then
  echo "[preview-runner] app/layout.tsx missing; creating minimal root layout"
  cat > app/layout.tsx <<'LAYOUT_EOF'
export default function RootLayout({
  children
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
LAYOUT_EOF
fi

if [ ! -d .next ]; then
  echo "[preview-runner] .next build artifacts not found, running npm run build"
  if ! npm run | grep -q " build"; then
    echo "[preview-runner] missing build script in package.json" >&2
    exit 1
  fi
  npm run build
else
  echo "[preview-runner] found existing .next build artifacts"
fi

if ! command -v npx >/dev/null 2>&1; then
  echo "[preview-runner] npx is not available" >&2
  exit 1
fi

if [ ! -x "./node_modules/.bin/next" ]; then
  echo "[preview-runner] next binary not found in node_modules; reinstalling dependencies"
  npm install --no-audit --no-fund
fi

if [ ! -x "./node_modules/.bin/next" ]; then
  echo "[preview-runner] next binary still not available after install" >&2
  exit 1
fi

echo "[preview-runner] running next start"
exec npx next start -H 0.0.0.0 -p "$PORT"
