"""Recover original aggregate Parquet schema from the lossless static dashboard files."""
import base64,gzip,json,shutil
from pathlib import Path
from datetime import date
import pyarrow as pa
import pyarrow.parquet as pq
root=Path(__file__).resolve().parents[1]; data=root/'docs/data'; out=root/'data/aggregated';out.mkdir(parents=True,exist_ok=True)
def unpack(files):
    return gzip.decompress(base64.b64decode(''.join((data/f).read_text() for f in files)))
for name,m in json.loads((data/'manifest.json').read_text()).items():
    obj=json.loads(unpack(m['files']));d=obj['dict'];c=obj['columns']
    cols={k:[d[k][i] for i in a] for k,a in zip(['day','region','state','district','age_field'],c)}
    cols['day']=[date.fromisoformat(x) for x in cols['day']];cols['activity']=c[-1]
    assert sum(cols['activity'])==m['total']
    pq.write_table(pa.table(cols),out/(name+'.parquet'))
shutil.copy(data/'audit.json',out/'audit.json')
(root/'data/india.geojson').write_bytes(unpack(json.loads((data/'map-manifest.json').read_text())))
shutil.copy(data/'boundary-source.json',root/'data/boundary-source.json')
print('Restored all three aggregate datasets and simplified map.')
