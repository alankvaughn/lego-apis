#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "Usage: $0 IMAGE_PATH [general|part|set|fig]" >&2
  exit 2
fi

IMAGE_PATH="$1"
ITEM_TYPE="${2:-part}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TOOLBOX_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
OUTPUT_PATH="$TOOLBOX_ROOT/output/brickscope_cli_output.txt"

case "$ITEM_TYPE" in
  general|part|set|fig) ;;
  *)
    echo "ERROR: unsupported type '$ITEM_TYPE'. Use general, part, set, or fig." >&2
    exit 2
    ;;
esac

if [[ ! -f "$IMAGE_PATH" ]]; then
  echo "ERROR: image does not exist: $IMAGE_PATH" >&2
  exit 2
fi

mkdir -p "$(dirname "$OUTPUT_PATH")"

{
  echo "# Command"
  echo "npx -y brickscope identify \"$IMAGE_PATH\" --type \"$ITEM_TYPE\" --json"
  echo
  echo "# Output"
  npx -y brickscope identify "$IMAGE_PATH" --type "$ITEM_TYPE" --json
} 2>&1 | tee "$OUTPUT_PATH"

echo "Saved Brickscope CLI output to $OUTPUT_PATH"
