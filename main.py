"""Local, single-user comparison of two answers against the same reference."""
import os
import re
import sqlite3
from contextlib import closing

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

app = FastAPI(title="InsightGuard AI")


class Pair(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    source: str = Field(min_length=1, max_length=12000)
    a: str = Field(min_length=1, max_length=3000)
    b: str = Field(min_length=1, max_length=3000)


class Decision(BaseModel):
    verdict: Literal["supported", "unsupported", "unclear"]


def connect():
    db = sqlite3.connect(os.getenv("DB_PATH", "reviews.db"))
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS claims (
        id INTEGER PRIMARY KEY, variant TEXT, claim TEXT, evidence TEXT,
        flag TEXT, verdict TEXT DEFAULT 'pending')""")
    return db


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text) if s.strip()]


def tokens(text):
    return set(re.findall(r'\d+(?:\.\d+)?%?|[^\W\d_]+', text.lower()))


def assess(claim, references):
    words = tokens(claim)
    best = max(references, key=lambda row: len(words & row[1]))
    sentence, source = best
    negatives = {"never", "not", "no", "without", "cannot"}
    if not words or len(words & source) / len(words) < .5:
        flag = "Low overlap"
    elif any(w[0].isdigit() for w in words - source):
        flag = "Check number"
    elif (words & negatives) != (source & negatives):
        flag = "Check negation"
    elif claim.casefold() == sentence.casefold():
        flag = "Exact match"
    else:
        flag = "Check wording"
    return sentence, flag


@app.post("/compare")
def compare(pair: Pair):
    refs = [(s, tokens(s)) for s in sentences(pair.source)]
    items = [(v, s) for v in ("a", "b") for s in sentences(getattr(pair, v))]
    if len(items) > 100 or len(refs) > 300:
        raise HTTPException(422, "Use at most 100 claims and 300 reference sentences.")
    with closing(connect()) as db, db:
        result = []
        for v, s in items:
            evidence, flag = assess(s, refs)
            cursor = db.execute(
                "INSERT INTO claims(variant,claim,evidence,flag) VALUES(?,?,?,?)",
                (v, s, evidence, flag))
            result.append(dict(db.execute("SELECT * FROM claims WHERE id=?",
                                          (cursor.lastrowid,)).fetchone()))
        return result


@app.patch("/claims/{item}")
def review(item: int, decision: Decision):
    with closing(connect()) as db, db:
        if not db.execute("UPDATE claims SET verdict=? WHERE id=?",
                          (decision.verdict, item)).rowcount:
            raise HTTPException(404, "Unknown claim")
    return decision


@app.get("/claims")
def history():
    with closing(connect()) as db:
        return [dict(row) for row in db.execute("SELECT * FROM claims ORDER BY id DESC LIMIT 100")]


app.mount("/", StaticFiles(directory="public", html=True))
