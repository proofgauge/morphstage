#!/usr/bin/env python3
"""Standalone read-only civil route JSON planner. Output is references, not motion."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.civil_world_route import plan_civil_world_route,CivilWorldRouteError

MAX_INPUT_BYTES=65536
MAX_JSON_DEPTH=16


def parse_request(raw):
    if type(raw) is not bytes or not 0<len(raw)<=MAX_INPUT_BYTES:
        raise CivilWorldRouteError("INVALID_INPUT","Expected at most 65536 UTF-8 JSON bytes")
    def no_duplicates(pairs):
        out={}
        for k,v in pairs:
            if k in out:raise CivilWorldRouteError("INVALID_INPUT","Duplicate JSON key")
            out[k]=v
        return out
    def no_nonfinite(_):
        raise CivilWorldRouteError("INVALID_INPUT","Nonfinite JSON number")
    def finite_float(value):
        v=float(value)
        if not math.isfinite(v):no_nonfinite(value)
        return v
    try:
        text=raw.decode("utf-8")
        # Bound lexical nesting before invoking the JSON decoder. Ignore
        # delimiters inside escaped strings; the decoder checks syntax.
        depth=0;quoted=False;escaped=False
        for ch in text:
            if quoted:
                if escaped:escaped=False
                elif ch=="\\":escaped=True
                elif ch=='"':quoted=False
            elif ch=='"':quoted=True
            elif ch in "[{":
                depth+=1
                if depth>MAX_JSON_DEPTH:
                    raise CivilWorldRouteError("INVALID_INPUT","JSON nesting budget exceeded")
            elif ch in "]}":
                depth-=1
                if depth<0:raise CivilWorldRouteError("INVALID_INPUT","Malformed JSON structure")
        return json.loads(text,object_pairs_hook=no_duplicates,parse_constant=no_nonfinite,parse_float=finite_float)
    except CivilWorldRouteError:raise
    except (ValueError,UnicodeError,RecursionError) as exc:
        raise CivilWorldRouteError("INVALID_INPUT","Malformed UTF-8 JSON input") from exc


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",nargs="?",default="-",help="Local JSON file, or stdin (-)")
    a=p.parse_args()
    try:
        if a.input=="-":raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        else:
            with Path(a.input).open("rb") as f:raw=f.read(MAX_INPUT_BYTES+1)
        out=plan_civil_world_route(parse_request(raw))
        print(json.dumps(out,indent=2,allow_nan=False))
    except OSError as exc:
        print(json.dumps({"error":{"code":"INVALID_INPUT","message":"Cannot read requested local input"}}),file=sys.stderr)
        return 2
    except CivilWorldRouteError as exc:
        print(json.dumps({"error":{"code":exc.code,"message":str(exc)}}),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":raise SystemExit(main())
