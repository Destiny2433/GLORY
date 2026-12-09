"""SQLite entry point for the ECWA Glory Concert website.

The feature-complete application lives in :mod:`app`.  Keeping this entry
point as a small SQLite wrapper prevents the local/demo deployment from
accidentally connecting to Supabase while ensuring both entry points use the
same routes, templates, security checks, and database schema.
"""

import os

os.environ["GLORY_SQLITE_ONLY"] = "1"

from app import app  # noqa: E402  (the environment flag must be set first)


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5066")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
        use_reloader=False,
    )
