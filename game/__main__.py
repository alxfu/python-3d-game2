"""``python -m game`` entry point (T012).

``--version`` is answered here, before ``game.main`` (and pygame) is
imported, so the flag prints exactly one line and never opens a window.
"""

import sys

from game.version import version_string

if "--version" in sys.argv[1:]:
    print(version_string())
    sys.exit(0)

from game.main import main

sys.exit(main())