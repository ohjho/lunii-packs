# RUNNING FROM PYTHON
run:
	uv run lunii-packs

# BINARY
build:
	uv run --with pyinstaller pyinstaller lunii-pm.spec

# CLEANING STUFF
mrproper: clean
	@rm -fr build
	@rm -fr dist

clean:
	@find . -type f -name '*.pyc' -delete
	@find . -type d -name '__pycache__' -delete
	@rm -rf .venv
