"""Export fitted webpage network as portable numeric arrays with hashed vocabulary."""
import joblib,json,hashlib
from sklearn.utils import murmurhash3_32
from public_model import pack
from context_features import PATH_WORDS
from neural import ROOT
from pathlib import Path

def export():
    vec,models,report=joblib.load(ROOT/'nn_halaman.joblib')
    assert report['selected']=='Tanh'
    net=models[2]
    vocab=[]
    for tag,v in vec.transformer_list:
        features=v.get_feature_names_out()
        ids=[abs(murmurhash3_32(str(k))) for k in features]
        assert len(set(ids))==len(ids)
        vocab.append([ids,v.idf_.tolist()])
    config=dict(vocab=vocab,weights=[pack(a) for a in net.coefs_],bias=[a.tolist() for a in net.intercepts_],
                temperature=report['trials']['Tanh']['temp'],routes=sorted(PATH_WORDS))
    Path('extension/page_data.js').write_text('const PAGE_NET='+json.dumps(config,separators=(',',':'))+';\n')

if __name__=='__main__':export()
