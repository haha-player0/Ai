"""Local, content-minimizing inputs. Never encode query strings, fragments or user IDs."""
import re
from urllib.parse import urlsplit

PATH_WORDS = set("""course courses learn learning tutorial tutorials article articles wiki docs documentation
training modules lesson lessons reference books academy syllabus education school science literasi mapel materi
templates template spreadsheet projects project boards board workspace workspace tasks issues calendar meeting
watch movies movie film series shows show episode episodes album song songs track music tv stream streaming videos
shorts reels reel comments status posts post feed pin timeline gallery meme memes gag shorts community
shop cart products product item listing buy store toko produk katalog belanja checkout sale
weather forecast news berita travel recipe recipes resep support help faq contact about settings privacy""".split())


def route(value):
    parsed=urlsplit('//'+str(value).strip().lower().split('://',1)[-1])
    return ' '.join('path'+w for w in parsed.path.split('/')[:5] if w in PATH_WORDS)


def speech(text):
    t=text.lower()
    signals=[]
    if '?' in t:signals.append('askmark')
    if '!' in t:signals.append('exclaim')
    if len(t.split())>45:signals.append('extendedpost')
    for name,pattern in (
        ('request',r'can (i|you|someone)|could (you|someone)|please|help|how (can|do|to)|tolong|bantu'),
        ('problem',r"can[’']?t|cannot|not able|not working|unable|error|failed|problem|wrong|tidak bisa|gagal"),
        ('assessment',r'deadline|due|quiz|exam|submission|submit|assignment|graded|ujian|tenggat'),
        ('immediate',r'now|immediately|today|urgent|asap|sekarang|segera|hari ini|menit|minutes?'),
        ('gratitude',r'thanks?|thank you|terima kasih|makasih'),
        ('defer',r'no rush|later|next week|tomorrow|tidak mendesak|kalau sempat|besok|nanti')):
        if re.search(r'\b(?:'+pattern+r')\b',t):signals.append('act'+name)
    return ' '.join(signals)


def augment(x,task,raw,url,style):
    if style=='speech':return (x+' '+speech(raw)).strip()
    if style=='route':return (x+' '+route(url)).strip()
    return x


def route_hint(x):
    groups=['course courses learn learning tutorial tutorials wiki docs documentation training modules lesson lessons reference books academy syllabus education school science literasi mapel materi',
            'templates template spreadsheet projects project boards board workspace tasks issues calendar meeting',
            'movies movie film series shows show episode episodes album song songs track music tv stream streaming',
            'shorts reels reel comments status posts post feed pin timeline memes gag meme',
            'shop cart products product item listing buy store toko produk katalog belanja checkout sale',
            'weather forecast news berita travel recipe recipes resep']
    tokens=set(x.split())
    choices=[i for i,g in enumerate(groups) if any('path'+w in tokens for w in g.split())]
    return choices[0] if len(choices)==1 else None
