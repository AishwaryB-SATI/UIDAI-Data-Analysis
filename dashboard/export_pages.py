"""Export exact aggregated data, dictionary-encoded and compressed for GitHub Pages."""
from pathlib import Path
import gzip,json,base64,sys
import pyarrow.parquet as pq
src=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
manifest={}
for f in sorted(src.glob('*.parquet')):
    df=pq.read_table(f).to_pandas()
    df['day']=df.day.astype(str)
    cols=['day','region','state','district','age_field']
    dictionaries={c:sorted(df[c].unique()) for c in cols}
    arrays=[df[c].map({v:i for i,v in enumerate(dictionaries[c])}).tolist() for c in cols]+[df.activity.tolist()]
    data=json.dumps({'dict':dictionaries,'columns':arrays},separators=(',',':')).encode()
    compressed=gzip.compress(data,mtime=0)
    # Small independent base64 sections for hosting and transport; concatenation decodes the single gzip.
    encoded=base64.b64encode(compressed).decode()
    names=[]
    for i in range(0,len(encoded),100000):
        name=f'{f.stem}-{i//100000:02d}.txt';(out/name).write_text(encoded[i:i+100000]);names.append(name)
    manifest[f.stem]={'files':names,'rows':len(df),'total':int(df.activity.sum()),'start':min(df.day),'end':max(df.day)}
    assert json.loads(gzip.decompress(base64.b64decode(encoded)))['columns'][-1]==df.activity.tolist()
(out/'manifest.json').write_text(json.dumps(manifest))
print(manifest)
