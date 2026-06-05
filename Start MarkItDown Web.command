#!/bin/zsh
cd "$(dirname "$0")"

if [[ ! -x ".venv/bin/python" ]]; then
  echo "Could not find .venv/bin/python."
  echo "Create the virtual environment and install MarkItDown before starting the web app."
  exit 1
fi

exec ".venv/bin/python" "webapp/app.py" --open
