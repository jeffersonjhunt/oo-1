# The Technical Reference (README.md): the drift check, its own tests, the index.
#
#   make check      # tools/check_docs.py
#   make test       # tools/test_check_docs.py, the check's own tests (when tools/ changes)
#   make index      # regenerate index/registers.json from the entries

PYTHON = python3 -I -B

check:
	$(PYTHON) tools/check_docs.py

test:
	$(PYTHON) tools/test_check_docs.py

index:
	$(PYTHON) tools/check_docs.py --write-index

.PHONY: check test index
