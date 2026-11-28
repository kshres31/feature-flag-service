import json
import os
import secrets
import sqlite3

from fastapi import Depends, FastAPI, Header, HTTPException, Request

from . import db
from .evaluate import evaluate
from .models import EvalRequest, FlagIn, FlagUpdate


def row_to_flag(row):
    flag = dict(row)
    flag["enabled"] = bool(flag["enabled"])
    flag["rules"] = json.loads(flag["rules"])
    return flag


def create_app(db_path=None, api_key=None):
    app = FastAPI(title="feature-flag-service")
    app.state.conn = db.connect(db_path)
    api_key = api_key or os.environ.get("FLAGS_API_KEY")

    def require_key(x_api_key: str = Header(default="")):
        # no key configured means writes are locked, not open
        if not api_key or not secrets.compare_digest(x_api_key, api_key):
            raise HTTPException(401, "missing or invalid X-API-Key")

    def get_flag_or_404(conn, key):
        row = conn.execute("SELECT * FROM flags WHERE key = ?", (key,)).fetchone()
        if row is None:
            raise HTTPException(404, f"flag '{key}' not found")
        return row_to_flag(row)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/flags")
    def list_flags(request: Request):
        rows = request.app.state.conn.execute("SELECT * FROM flags ORDER BY key").fetchall()
        return [row_to_flag(r) for r in rows]

    @app.post("/flags", status_code=201, dependencies=[Depends(require_key)])
    def create_flag(flag: FlagIn, request: Request):
        conn = request.app.state.conn
        try:
            with conn:
                conn.execute(
                    "INSERT INTO flags (key, description, enabled, rollout, rules)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (flag.key, flag.description, flag.enabled, flag.rollout,
                     json.dumps([r.model_dump() for r in flag.rules])),
                )
        except sqlite3.IntegrityError:
            raise HTTPException(409, f"flag '{flag.key}' already exists")
        return get_flag_or_404(conn, flag.key)

    @app.get("/flags/{key}")
    def get_flag(key: str, request: Request):
        return get_flag_or_404(request.app.state.conn, key)

    @app.patch("/flags/{key}", dependencies=[Depends(require_key)])
    def update_flag(key: str, changes: FlagUpdate, request: Request):
        conn = request.app.state.conn
        get_flag_or_404(conn, key)
        fields = changes.model_dump(exclude_none=True)
        if "rules" in fields:
            fields["rules"] = json.dumps(fields["rules"])
        if fields:
            sets = ", ".join(f"{name} = ?" for name in fields)
            with conn:
                conn.execute(
                    f"UPDATE flags SET {sets}, updated_at = CURRENT_TIMESTAMP WHERE key = ?",
                    (*fields.values(), key),
                )
        return get_flag_or_404(conn, key)

    @app.delete("/flags/{key}", status_code=204, dependencies=[Depends(require_key)])
    def delete_flag(key: str, request: Request):
        conn = request.app.state.conn
        get_flag_or_404(conn, key)
        with conn:
            conn.execute("DELETE FROM flags WHERE key = ?", (key,))

    @app.post("/evaluate")
    def evaluate_flags(body: EvalRequest, request: Request):
        rows = request.app.state.conn.execute("SELECT * FROM flags").fetchall()
        return {r["key"]: evaluate(row_to_flag(r), body.user) for r in rows}

    return app


app = create_app()
