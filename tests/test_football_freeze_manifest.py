"""Exact input evidence is additive, shared and immutable."""
import gzip
import hashlib
import json

import pandas as pd
import pytest

from bbtahmin.football import daily
from bbtahmin.football.data import load, row, write_json
from scripts.run_football_stack_shadow import file_hash


def archive(tmp_path):
    root=tmp_path/'data/football'; root.mkdir(parents=True)
    history=[row('EN1','2026-27',(pd.Timestamp('2026-04-25')+pd.Timedelta(days=i)).strftime('%Y-%m-%d'),
                 'A' if i%2 else 'B','B' if i%2 else 'A',[i%4,i%3],'source','2026-10-25T11:00Z')
             for i in range(160)]
    games=[row('EN1','2026-27',date,'A','B',None,'source','2026-10-25T11:00Z')
           for date in ['2026-10-27','2026-10-28']]
    path=root/'EN1_2026.json.gz'
    path.write_bytes(gzip.compress(json.dumps({'rows':history+games}).encode(),mtime=0))
    write_json(root/'collection.json',dict(checked_at_utc='2026-10-25T11:00Z',errors=[]))
    write_json(root/'fixture_reviews.json',dict(spec='football-fixture-reviews-v1',reviews={}))
    return root,path


def test_exact_raw_manifest_shared_and_immutable(tmp_path):
    root,path=archive(tmp_path); output=tmp_path/'ledger'
    def run():
        return daily.run(root=root,output=output,now='2026-10-25T12:00Z',require_fixture_confirmation=False)
    assert len(run()['forecasts'])==2
    records=list((output/'forecasts').glob('*.json'))
    originals={p:p.read_bytes() for p in records}
    saved=[json.loads(v) for v in originals.values()]
    sha=saved[0]['archive_manifest_sha256']
    assert {r['archive_manifest_sha256'] for r in saved}=={sha}
    manifests=list((output/'archive_manifests').glob('*.json'))
    assert len(manifests)==1 and manifests[0].stem==sha
    manifest=json.loads(manifests[0].read_bytes())
    assert daily.digest(manifest)==sha
    inputs=[path,root/'fixture_reviews.json']
    assert manifest['archive_files']=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    assert manifest['raw_archive_sha256']==file_hash(inputs,tmp_path)
    frame=load(root);frame=frame.astype(object).where(pd.notna(frame),None)
    assert manifest['normalized_archive_sha256']==daily.digest(frame.to_json(orient='records'))==saved[0]['archive_sha256']
    # Recompress the exact content with a different header: normalized identity unchanged,
    # raw byte identity differs, and the first immutable receipts stay untouched.
    before=manifests[0].read_bytes()
    path.write_bytes(gzip.compress(gzip.decompress(path.read_bytes()),mtime=1))
    captured={};load(root,raw_inputs=captured)
    assert captured[path.name]!=manifest['archive_files'][path.name]
    run()
    assert all(p.read_bytes()==raw for p,raw in originals.items())
    assert manifests[0].read_bytes()==before
    assert len(list((output/'archive_manifests').glob('*.json')))==1
    manifests[0].write_bytes(b'{}')
    with pytest.raises(ValueError,match='manifest mismatch'):
        run()
    manifests[0].unlink()
    with pytest.raises(ValueError,match='Missing/invalid'):
        run()


def test_review_change_during_load_refuses_freeze(tmp_path,monkeypatch):
    root,_=archive(tmp_path)
    def changing(root,**kwargs):
        frame=load(root,**kwargs)
        write_json(root/'fixture_reviews.json',dict(spec='football-fixture-reviews-v1',reviews={},changed=True))
        return frame
    monkeypatch.setattr(daily,'load',changing)
    with pytest.raises(ValueError,match='review changed'):
        daily.run(root=root,output=tmp_path/'ledger',now='2026-10-25T12:00Z',require_fixture_confirmation=False)
    assert not list((tmp_path/'ledger/forecasts').glob('*.json'))
