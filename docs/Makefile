# The Technical Reference (README.md): the drift check, its own tests, the index.
#
#   make check      # tools/check_docs.py, then tools/test_check_docs.py
#   make coverage   # what is written, and what isn't yet
#   make index      # regenerate index/registers.json from the entries
#   make prune      # take what is written now off tools/unwritten.txt

PYTHON = python3 -I -B

check:
	$(PYTHON) tools/check_docs.py
	$(PYTHON) tools/test_check_docs.py

coverage:
	$(PYTHON) tools/check_docs.py --coverage

index:
	$(PYTHON) tools/check_docs.py --write-index

prune:
	$(PYTHON) tools/check_docs.py --prune

.PHONY: check coverage index prune
