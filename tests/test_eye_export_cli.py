"""CLI selection tests only; no fake model, generated geometry or network."""
import json
import sys
from pathlib import Path

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import export_gnm


@pytest.mark.parametrize("flags,expected",[
    ([],True),(["--eye-pivots"],True),(["--legacy-eye-pivots"],False),
])
def test_cli_selects_verified_default_and_legacy_opt_out(tmp_path,monkeypatch,flags,expected):
    out=tmp_path/"out"
    studio=tmp_path/"studio"
    args=["export_gnm.py","--out",str(out),"--weights",str(tmp_path/"unused.npz"),*flags]
    monkeypatch.setattr(sys,"argv",args)
    monkeypatch.setattr(export_gnm,"STUDIO_DIR",studio)
    recorded=[]
    def checked_export(path,weights,*,license_file=None,eye_pivots=False):
        recorded.append(eye_pivots)
        path.mkdir()
        chunks={}
        if eye_pivots:
            chunks["eyeBindDeltas"]={"shape":[len(export_gnm.MORPH_NAMES),2,3],"bytes":len(export_gnm.MORPH_NAMES)*24}
        # A manifest-only parser fixture, never usable as an asset.
        (path/"body.json").write_text(json.dumps({"chunks":chunks}))
    monkeypatch.setattr(export_gnm,"export",checked_export)
    monkeypatch.setattr(export_gnm.shutil,"copy2",lambda *a:None)
    export_gnm.main()
    assert recorded==[expected]


def test_cli_conflicting_flags_fail_before_export(monkeypatch):
    monkeypatch.setattr(sys,"argv",["export_gnm.py","--eye-pivots","--legacy-eye-pivots"])
    def fail(*a,**kw):
        pytest.fail("Conflicting flags must not export")
    monkeypatch.setattr(export_gnm,"export",fail)
    with pytest.raises(SystemExit) as error:
        export_gnm.main()
    assert error.value.code==2


def test_cli_requested_extension_absence_is_not_success(tmp_path,monkeypatch):
    out=tmp_path/"out"
    monkeypatch.setattr(sys,"argv",["export_gnm.py","--out",str(out)])
    def omit(path,*a,**kw):
        path.mkdir()
        (path/"body.json").write_text('{"chunks":{}}')
    monkeypatch.setattr(export_gnm,"export",omit)
    with pytest.raises(ValueError,match="omitted"):
        export_gnm.main()
