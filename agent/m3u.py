"""Parser M3U seguro com separacao real de canais, filmes e series."""
import re
import hashlib
import unicodedata
from urllib.parse import urlparse

ATTR=re.compile(
    r'([\w-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s,]+))'
)

EPISODE=re.compile(
    r'\bS(\d{1,3})\s*E(\d{1,4})\b|\b(\d{1,3})x(\d{1,4})\b',
    re.I
)

MOVIE_EXT=re.compile(
    r'\.(mp4|mkv|avi|mov|m4v|webm)$',
    re.I
)

LIVE_EXT=re.compile(
    r'\.(m3u8|ts)$',
    re.I
)

def normalize(s):
    return ' '.join(
        re.sub(
            r'[^\w ]',
            ' ',
            unicodedata.normalize(
                'NFKD',
                str(s or '')
            ).casefold()
        ).split()
    )

def detected_type(item,url):
    p=urlparse(url)
    path=(p.path or '').lower()
    name=item.get('name','')

    ep=EPISODE.search(name)

    if ep or '/series/' in path:
        return 'series',ep

    if '/movie/' in path or MOVIE_EXT.search(path):
        return 'movie',None

    if '/live/' in path or LIVE_EXT.search(path):
        return 'live',None

    return None,None

def parse(lines,kind='auto',limit=100000):
    pending=None
    count=0

    for raw in lines:

        line=raw.lstrip('\ufeff').strip()

        if line.startswith('#EXTINF:'):

            quote=None
            sep=None

            for i,ch in enumerate(line):

                if ch in ['"',"'"]:

                    if quote==ch:
                        quote=None

                    elif quote is None:
                        quote=ch

                elif ch==',' and quote is None:
                    sep=i
                    break

            attrs={
                m[0]:next(
                    (
                        x
                        for x in m[1:]
                        if x
                    ),
                    ''
                )
                for m in ATTR.findall(
                    line[:sep]
                    if sep is not None
                    else line
                )
            }

            pending={
                'name':(
                    line[sep+1:].strip()
                    if sep is not None
                    else attrs.get('tvg-name','')
                ),
                'group':attrs.get(
                    'group-title',
                    'Sem categoria'
                ),
                'icon':attrs.get(
                    'tvg-logo',
                    ''
                ),
                'tvg_id':attrs.get(
                    'tvg-id',
                    ''
                ),
                'tmdb_id':attrs.get(
                    'tmdb-id',
                    ''
                )
            }

            continue

        if (
            not line
            or line.startswith('#')
            or not pending
        ):
            continue

        count+=1

        if count>limit:
            raise ValueError(
                'A lista excede o limite de itens.'
            )

        item=pending
        pending=None

        p=urlparse(line)

        if (
            p.scheme not in ['http','https']
            or not p.hostname
        ):
            yield {
                **item,
                'error':'URL de mídia não suportada.'
            }
            continue

        if not item['name']:
            yield {
                **item,
                'error':'Item sem nome.'
            }
            continue

        item['url']=line

        detected,ep=detected_type(
            item,
            line
        )

        # Quando uma tela específica for usada,
        # NÃO transforma outro conteúdo naquele tipo.
        # Apenas deixa passar o conteúdo correspondente.
        if kind!='auto':

            if detected is None:
                yield {
                    **item,
                    'error':
                    'Tipo do item não pôde ser identificado.'
                }
                continue

            if detected!=kind:
                # Exemplo:
                # tela Filmes ignora canais e séries.
                continue

            item['type']=detected

        else:

            item['type']=detected

            if not item['type']:
                yield {
                    **item,
                    'error':
                    'Tipo ambíguo. Use a área de '
                    'Canais, Filmes ou Séries.'
                }
                continue

        if item['type']=='series':

            if ep is None:
                ep=EPISODE.search(
                    item['name']
                )

            if not ep:
                yield {
                    **item,
                    'error':
                    'Série sem temporada e episódio '
                    'no nome (S01E01).'
                }
                continue

            item['season']=int(
                ep[1] or ep[3]
            )

            item['episode']=int(
                ep[2] or ep[4]
            )

            item['series_title']=(
                item['name'][:ep.start()]
                .strip(' -._')
            )

            if not item['series_title']:
                yield {
                    **item,
                    'error':
                    'Nome da série ausente.'
                }
                continue

        identity='|'.join([
            item['type'],
            normalize(item['group']),
            normalize(item['name'])
        ])

        item['key']=hashlib.sha256(
            identity.encode()
        ).hexdigest()

        yield item
