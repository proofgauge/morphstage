"""Selected textile surface response and exact cross-runtime fixture values."""
from pathlib import Path
from types import SimpleNamespace
import json,sys,math
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'blender'))
from lib.fabric_reflectance import TEXTILES, fabric_surface_parameters, configure_textile_bsdf

SPECS=json.loads((ROOT/'schema'/'wardrobe.json').read_text())['fabrics']
FIXTURE=json.loads((ROOT/'tests'/'fixtures'/'fabric_reflectance.json').read_text())

@pytest.mark.parametrize('row',FIXTURE)
def test_shared_reference(row):
    p=fabric_surface_parameters(row['fabric'],SPECS[row['fabric']],row['wetness'])
    assert p==pytest.approx(row['parameters'],abs=1e-12)
    fake=SimpleNamespace(inputs={k:SimpleNamespace(default_value=None) for k in (
        'Base Color','Roughness','Metallic','Specular IOR Level','Sheen Weight','Sheen Roughness','Coat Weight','Coat Roughness')})
    got=configure_textile_bsdf(fake,row['color'],row['darken'],row['fabric'],SPECS[row['fabric']],row['wetness'])
    assert got==p
    assert fake.inputs['Base Color'].default_value==pytest.approx((*row['linear_rgb'],1),abs=1e-12)
    assert fake.inputs['Coat Weight'].default_value==p['coat']
    assert fake.inputs['Specular IOR Level'].default_value==p['specular']

def test_dry_authoring_and_wet_continuity():
    for textile in TEXTILES:
        s=SPECS[textile]
        a=fabric_surface_parameters(textile,s,0)
        b=fabric_surface_parameters(textile,s,1e-8)
        c=fabric_surface_parameters(textile,s,1)
        assert a['roughness']==s['roughness']
        assert a['sheen']==s['sheen']
        assert a['coat']==0 and a['metalness']==0
        assert b==pytest.approx(a,abs=1e-8)
        assert c['roughness']<a['roughness'] and c['sheen']<a['sheen']
        assert 0<c['coat']<=.35 and c['metalness']==0
    for v in [float('nan'),float('inf'),float('-inf')]:
        with pytest.raises(ValueError): fabric_surface_parameters('cotton',SPECS['cotton'],v)
    for k in ['marble','metal','leather','unknown']:
        with pytest.raises(ValueError): fabric_surface_parameters(k,SPECS.get(k,{}),0)
