.PHONY: all export

all: export

export:
	marimo export html-wasm -f main.py -o docs
