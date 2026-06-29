"""Run the web application.

    py run_web.py            # serves on http://127.0.0.1:8000
    py -m uvicorn web.app:app --reload   # equivalent, with auto-reload
"""

from __future__ import annotations

import uvicorn


def main() -> None:
    uvicorn.run("web.app:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()
