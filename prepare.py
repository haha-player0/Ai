"""Optional downloads. No participant data is sent. Run before collection."""
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from io import BytesIO
import pandas as pd
from deepfocus import prepare_sms, templates

folder=Path('private')
templates(folder)
lex=folder/'kamus.csv'
if not lex.exists():
    url='https://raw.githubusercontent.com/nasalsabila/kamus-alay/master/colloquial-indonesian-lexicon.csv'
    with urlopen(url,timeout=45) as stream:
        data=pd.read_csv(stream,usecols=['slang','formal']).dropna().drop_duplicates('slang')
    data.to_csv(lex,index=False,mode='x')
    print(len(data),'entri kamus')
raw=folder/'raw_sms.csv'
if not raw.exists() and (folder/'test_input.csv').exists():raw=folder/'test_input.csv'
if not raw.exists():
    url='https://www.kaggle.com/api/v1/datasets/download/bobsteward/dataset-sms-spam-indonesia'
    with urlopen(url,timeout=45) as stream, ZipFile(BytesIO(stream.read())) as z:
        name=next(n for n in z.namelist() if n.lower().endswith('.csv'))
        raw.write_bytes(z.read(name))
if not (folder/'sms.csv').exists():
    prepare_sms(raw,folder/'sms.csv')
    print('Periksa label dan anonimisasi private/sms.csv sebelum training.')
