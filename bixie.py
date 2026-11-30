"""Abre Bixie desde la raíz del proyecto."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from sd.bixie import main


if __name__ == "__main__":
    raise SystemExit(main())
