import shutil
"""Banners PNG e vídeos MP4 locais, sem serviços externos de geração."""
import base64, io, math, subprocess, json, time, hmac, hashlib, urllib.request, urllib.error
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import httpx

FORMATS={'story':(1080,1920),'feed':(1080,1350),'square':(1080,1080),'landscape':(1920,1080)}
FONT_DIR=Path(__file__).with_name('media_fonts')

def font(size,bold=False):
    p=FONT_DIR/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    if not p.exists(): p=Path('/usr/share/fonts/truetype/dejavu')/p.name
    return ImageFont.truetype(str(p),int(size))

def color(s): return tuple(int(s[i:i+2],16) for i in (1,3,5))
def mix(a,b,amount): return tuple(int(x*(1-amount)+y*amount) for x,y in zip(a,b))
def fit(draw,text,size,width,bold=False):
    text=str(text or '')
    while size>16 and draw.textlength(text,font=font(size,bold))>width: size-=1
    f=font(size,bold)
    while draw.textlength(text,font=f)>width and len(text)>1: text=text[:-2]+'…'
    return text,f

def logo_image(value):
    if not value: return None
    try:
        with Image.open(io.BytesIO(base64.b64decode(value))) as im: return im.convert('RGBA')
    except Exception: return None

def team_badge(team_id,cache):
    if not team_id or not str(team_id).isdigit(): return None
    p=cache/(str(int(team_id))+'.png'); cache.mkdir(parents=True,exist_ok=True)
    try:
        if not p.exists():
            with httpx.Client(timeout=8,follow_redirects=False,trust_env=False) as c:
                with c.stream('GET',f'https://media.api-sports.io/football/teams/{int(team_id)}.png') as r:
                    r.raise_for_status(); raw=bytearray()
                    for b in r.iter_bytes():
                        raw.extend(b)
                        if len(raw)>1024*1024: return None
            with Image.open(io.BytesIO(raw)) as im:
                if im.width*im.height>2000000: return None
                im=im.convert('RGBA'); im.thumbnail((160,160)); im.save(p,'PNG')
        with Image.open(p) as im: return im.convert('RGBA')
    except Exception: return None

def background(draw,W,H,bg,accent,lighting,overlay):
    """Cria uma atmosfera de estádio em camadas, sem depender de imagens externas."""
    for y in range(H):
        t=y/max(H-1,1)
        top=mix(bg,(4,10,23),.28)
        bottom=mix(bg,(255,255,255),.07 if lighting=='soft' else .02)
        draw.line((0,y,W,y),fill=mix(top,bottom,t))
    glow=Image.new('RGBA',(W,H),(0,0,0,0)); g=ImageDraw.Draw(glow)
    if lighting=='neon':
        g.ellipse((-W*.22,-H*.08,W*.52,H*.54),fill=(*accent,72))
        g.ellipse((W*.47,-H*.15,W*1.24,H*.48),fill=(111,72,255,58))
    elif lighting=='soft':
        g.ellipse((W*.33,-H*.18,W*1.25,H*.55),fill=(*accent,45))
    else:
        g.ellipse((W*.48,-H*.22,W*1.28,H*.39),fill=(*accent,58))
        for x in (W*.08,W*.34,W*.67,W*.93):
            g.polygon([(x-42,0),(x+42,0),(x+W*.12,H*.54),(x-W*.12,H*.54)],fill=(*accent,30))
    glow=glow.filter(ImageFilter.GaussianBlur(max(14,int(W*.025))))
    draw._image.alpha_composite(glow) if hasattr(draw,'_image') else None
    if overlay:
        line=mix(bg,accent,.24); horizon=int(H*.78)
        draw.rectangle((0,horizon,W,H),fill=mix(bg,(10,74,48),.18))
        draw.line((0,horizon,W,horizon),fill=line,width=3)
        for x in range(-W,W*2,max(1,W//7)): draw.line((W//2,horizon,x,H),fill=line,width=1)
        draw.ellipse((W*.39,horizon+H*.07,W*.61,horizon+H*.30),outline=line,width=2)
        draw.line((W*.5,horizon,W*.5,H),fill=line,width=2)

def paste_badge(im,badge,cx,cy,size):
    if badge is None: return False
    badge=badge.copy(); badge.thumbnail((size,size))
    plate=Image.new('RGBA',(size+24,size+24),(0,0,0,0)); p=ImageDraw.Draw(plate)
    p.ellipse((3,5,size+21,size+23),fill=(0,0,0,55))
    p.ellipse((1,1,size+19,size+19),fill=(255,255,255,238),outline=(255,255,255,100),width=2)
    plate.alpha_composite(badge,((plate.width-badge.width)//2,(plate.height-badge.height)//2))
    im.alpha_composite(plate,(int(cx-plate.width/2),int(cy-plate.height/2)))
    return True

def match_card(im,draw,g,badges,x,y,w,h,accent,style,show_time):
    x,y,w,h=map(int,(x,y,w,h)); card=(16,28,47); edge=mix(card,accent,.52)
    shadow=(x+5,y+8,x+w+5,y+h+8)
    draw.rounded_rectangle(shadow,radius=24,fill=(3,8,16,110))
    draw.rounded_rectangle((x,y,x+w,y+h),radius=24,fill=card,outline=edge,width=2)
    draw.rounded_rectangle((x,y,x+8,y+h),radius=4,fill=accent)
    league,f=fit(draw,g.get('league','FUTEBOL').upper(),20 if h>170 else 16,w-230,True)
    draw.text((x+29,y+22),league,font=f,fill=mix(accent,(255,255,255),.18))
    if show_time:
        draw.rounded_rectangle((x+w-151,y+15,x+w-23,y+59),radius=13,fill=mix(card,accent,.38),outline=mix(card,accent,.62),width=1)
        draw.text((x+w-87,y+37),g.get('time','--:--'),font=font(22,True),fill='white',anchor='mm')
    cy=int(y+h*.64); left=int(x+w*.25); right=int(x+w*.75); badge_size=94 if h>=220 else 0
    home_badge=(badges or {}).get(g.get('home_id')); away_badge=(badges or {}).get(g.get('away_id'))
    if style=='split':
        draw.rounded_rectangle((x+17,y+77,x+w//2-7,y+h-18),radius=17,fill=mix(card,accent,.20))
        draw.rounded_rectangle((x+w//2+7,y+77,x+w-17,y+h-18),radius=17,fill=mix(card,accent,.07))
        draw.line((x+w//2,y+91,x+w//2,y+h-31),fill=mix(card,accent,.45),width=2)
    elif style=='scoreboard':
        draw.rounded_rectangle((x+w*.345,cy-35,x+w*.655,cy+35),radius=16,fill=mix(card,accent,.53),outline=mix(accent,(255,255,255),.35),width=1)
        draw.text((x+w*.5,cy),'VS',font=font(29,True),fill='white',anchor='mm')
    else:
        draw.ellipse((x+w*.455,cy-34,x+w*.545,cy+34),fill=mix(card,accent,.28),outline=mix(card,accent,.55),width=1)
        draw.text((x+w*.5,cy),'VS',font=font(22,True),fill='white',anchor='mm')
    for side,cx,badge in [('home',left,home_badge),('away',right,away_badge)]:
        has_badge=bool(badge_size and paste_badge(im,badge,cx,cy-48,badge_size))
        text_y=cy+42 if has_badge else cy
        value,f=fit(draw,g.get(side,''),34 if h>170 else 24,w*.36,True)
        draw.text((cx,text_y),value,font=f,fill='white',anchor='mm')

def compose(games,config,day,page,pages,badges=None):
    W,H=FORMATS[config['format']]; landscape=W>H; pad=88 if landscape else 64
    bg=color(config['background']); accent=color(config['accent']); lighting=config.get('football_lighting','stadium')
    im=Image.new('RGBA',(W,H),(*bg,255)); draw=ImageDraw.Draw(im)
    background(draw,W,H,bg,accent,lighting,config.get('football_overlay',True))
    brand=config['brand'].strip() or 'JOGOS DO DIA'; logo=logo_image(config.get('logo',''))
    if logo:
        logo.thumbnail((260,95)); im.alpha_composite(logo,(pad,52))
    else:
        name,f=fit(draw,brand.upper(),28,600,True); draw.text((pad,62),name,font=f,fill='white')
    tag='FUTEBOL AO VIVO' if lighting=='neon' else 'AGENDA DO FUTEBOL'
    draw.rounded_rectangle((W-pad-282,54,W-pad,104),radius=25,fill=accent)
    draw.text((W-pad-141,79),tag,font=font(16,True),fill=bg,anchor='mm')
    title=config['title'] or 'Jogos do dia'; text,f=fit(draw,title.upper(),78 if not landscape else 82,W-2*pad,True)
    draw.text((pad,166),text,font=f,fill='white')
    top=282
    if config.get('football_show_date',True):
        display='/'.join(reversed(day.split('-')))
        subtitle=display
        if config.get('football_show_time',True): subtitle+='  •  HORÁRIOS DE '+config['timezone'].split('/')[-1].replace('_',' ').upper()
        draw.text((pad,268),subtitle,font=font(22,True),fill=(185,204,222))
        top=344
    bottom=H-188; gap=18; available=bottom-top
    ch=min((available-gap*(len(games)-1))/max(1,len(games)),410 if not landscape else 300)
    for index,g in enumerate(games):
        match_card(im,draw,g,badges,pad,top+index*(ch+gap),W-2*pad,ch,accent,config.get('football_match_style','versus'),config.get('football_show_time',True))
    draw.line((pad,H-132,W-pad,H-132),fill=mix(bg,accent,.48),width=2)
    footer,f=fit(draw,config['footer'],22,W-2*pad-105)
    draw.text((pad,H-99),footer,font=f,fill=(191,207,223))
    draw.text((W-pad,H-87),f'{page:02d} / {pages:02d}',font=font(19,True),fill=accent,anchor='rm')
    return im.convert('RGB')


# ============================================================
# ATUALIZE RAPIDAPI MODELO REAL V1
# ============================================================

RAPID_ENV=Path(
    "/etc/xui-gestor-teste/rapidapi_image.env"
)

MODELO_SECRET=Path(
    "/etc/xui-gestor-teste/modelos_publicos.secret"
)

MODELOS_ROOT=Path(
    "/opt/infoserversbot/conteudos"
).resolve()


def _ler_env_seguro():

    dados={}

    if not RAPID_ENV.is_file():

        raise RuntimeError(
            "Integração de imagem não configurada."
        )

    for linha in RAPID_ENV.read_text(
        encoding="utf-8"
    ).splitlines():

        linha=linha.strip()

        if (
            not linha
            or
            linha.startswith("#")
            or
            "=" not in linha
        ):
            continue

        chave,valor=linha.split(
            "=",
            1
        )

        dados[
            chave.strip()
        ]=(
            valor.strip()
            .strip('"')
            .strip("'")
        )

    return dados


def _url_modelo_temporaria(
    caminho
):

    arquivo=Path(
        caminho
    ).resolve()

    if (
        arquivo != MODELOS_ROOT
        and
        MODELOS_ROOT not in arquivo.parents
    ):

        raise RuntimeError(
            "Referência visual fora da biblioteca."
        )

    if not arquivo.is_file():

        raise RuntimeError(
            "Referência visual não encontrada."
        )

    secret=MODELO_SECRET.read_text(
        encoding="utf-8"
    ).strip()

    if not secret:

        raise RuntimeError(
            "Secret de imagem temporária vazio."
        )

    rel=str(
        arquivo.relative_to(
            MODELOS_ROOT
        )
    )

    exp=int(
        time.time()
    )+900

    mensagem=(
        f"{rel}|{exp}"
    ).encode(
        "utf-8"
    )

    sig=hmac.new(
        secret.encode(
            "utf-8"
        ),
        mensagem,
        hashlib.sha256
    ).hexdigest()

    from urllib.parse import urlencode

    query=urlencode({
        "path":rel,
        "exp":exp,
        "sig":sig,
    })

    return (
        "https://super.atualize.click/"
        "api/public/modelo-temp?"
        +query
    )


def _url_badge_temporaria(team_id):

    team_id=int(team_id)

    if team_id <= 0:
        raise ValueError(
            "ID de time inválido."
        )

    secret=MODELO_SECRET.read_text(
        encoding="utf-8"
    ).strip()

    if not secret:
        raise RuntimeError(
            "Secret de imagem temporária vazio."
        )

    exp=int(time.time())+900

    identificador=f"badge:{team_id}"

    mensagem=(
        f"{identificador}|{exp}"
    ).encode("utf-8")

    sig=hmac.new(
        secret.encode("utf-8"),
        mensagem,
        hashlib.sha256
    ).hexdigest()

    from urllib.parse import urlencode

    query=urlencode({
        "team_id":team_id,
        "exp":exp,
        "sig":sig,
    })

    return (
        "https://super.atualize.click/"
        "api/public/badge-temp?"
        +query
    )


def _texto_jogos(
    games,
    day
):

    data_br="/".join(
        reversed(
            day.split("-")
        )
    )

    linhas=[
        f"DATE: {data_br}",
    ]

    for indice,g in enumerate(
        games,
        1
    ):

        linha=(
            f"MATCH {indice}: "
            f"{g.get('home','')} "
            f"vs "
            f"{g.get('away','')} | "
            f"{g.get('time','--:--')} | "
            f"{g.get('league','Futebol')}"
        )

        canais=g.get(
            "channels",
            []
        )

        if canais:

            linha+=(
                " | CHANNEL: "
                +", ".join(
                    str(x)
                    for x in canais
                )
            )

        linhas.append(
            linha
        )

    return "\n".join(
        linhas
    )


def _aplicar_logo_config(
    imagem_path,
    config
):

    logo=logo_image(
        config.get(
            "logo",
            ""
        )
    )

    if logo is None:

        return

    with Image.open(
        imagem_path
    ) as original:

        base=original.convert(
            "RGBA"
        )

    alpha=logo.getchannel(
        "A"
    )

    bbox=alpha.getbbox()

    if bbox:

        logo=logo.crop(
            bbox
        )

    if (
        logo.width<=0
        or
        logo.height<=0
    ):
        return

    max_w=int(
        base.width*0.28
    )

    max_h=int(
        base.height*0.09
    )

    escala=min(
        max_w/logo.width,
        max_h/logo.height,
        1.0,
    )

    logo=logo.resize(
        (
            max(
                1,
                int(
                    logo.width
                    *escala
                )
            ),
            max(
                1,
                int(
                    logo.height
                    *escala
                )
            ),
        ),
        Image.Resampling.LANCZOS
    )

    x=(
        base.width
        -logo.width
    )//2

    y=max(
        20,
        int(
            base.height*0.018
        )
    )

    base.alpha_composite(
        logo,
        (
            x,
            y
        )
    )

    base.convert(
        "RGB"
    ).save(
        imagem_path,
        "PNG",
        optimize=True
    )



# ATUALIZE RIVALIDADE LAYOUT1 DETERMINISTICO V1

def _rivalidade_valor_texto(valor):
    """
    Normaliza textos vindos do jogo sem inventar informacao.
    Tambem aceita listas/dicionarios usados em canais.
    """

    if valor is None:
        return ""

    if isinstance(valor, str):
        return valor.strip()

    if isinstance(valor, dict):
        for chave in (
            "name",
            "nome",
            "channel",
            "canal",
            "title",
            "titulo",
            "label",
        ):
            atual=valor.get(chave)

            if atual:
                return str(atual).strip()

        partes=[]

        for atual in valor.values():
            texto=_rivalidade_valor_texto(atual)

            if texto and texto not in partes:
                partes.append(texto)

        return " • ".join(partes)

    if isinstance(
        valor,
        (
            list,
            tuple,
            set,
        )
    ):
        partes=[]

        for atual in valor:
            texto=_rivalidade_valor_texto(atual)

            if texto and texto not in partes:
                partes.append(texto)

        return " • ".join(partes)

    return str(valor).strip()


def _rivalidade_fonte_layout1(
    draw,
    texto,
    caixa,
    tamanho_max,
    tamanho_min=16,
    stroke=2,
):
    """
    Escolhe automaticamente o maior tamanho de fonte
    que cabe na caixa sem cortar o texto.
    """

    x0,y0,x1,y1=caixa

    largura=max(
        1,
        x1-x0
    )

    altura=max(
        1,
        y1-y0
    )

    fontes=[
        Path(
            "/usr/share/fonts/truetype/roboto/unhinted/"
            "RobotoCondensed-Bold.ttf"
        ),
        Path(
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSansCondensed-Bold.ttf"
        ),
        Path(
            "/usr/share/fonts/truetype/dejavu/"
            "DejaVuSans-Bold.ttf"
        ),
    ]

    for tamanho in range(
        int(tamanho_max),
        int(tamanho_min)-1,
        -1,
    ):
        fonte=None

        for fonte_path in fontes:
            try:
                if fonte_path.is_file():
                    fonte=ImageFont.truetype(
                        str(fonte_path),
                        tamanho
                    )
                    break
            except Exception:
                fonte=None

        if fonte is None:
            continue

        box=draw.textbbox(
            (0,0),
            texto,
            font=fonte,
            stroke_width=stroke,
        )

        tw=box[2]-box[0]
        th=box[3]-box[1]

        if (
            tw <= largura-14
            and
            th <= altura-8
        ):
            return fonte

    for fonte_path in fontes:
        try:
            if fonte_path.is_file():
                return ImageFont.truetype(
                    str(fonte_path),
                    tamanho_min
                )
        except Exception:
            pass

    return ImageFont.load_default()


def _rivalidade_texto_centralizado(
    base,
    draw,
    texto,
    caixa,
    tamanho_max,
    tamanho_min=16,
    stroke=3,
):
    if not texto:
        return

    fonte=_rivalidade_fonte_layout1(
        draw,
        texto,
        caixa,
        tamanho_max,
        tamanho_min,
        stroke,
    )

    x0,y0,x1,y1=caixa

    cx=(x0+x1)//2
    cy=(y0+y1)//2

    draw.text(
        (cx,cy),
        texto,
        font=fonte,
        fill=(255,255,255,255),
        anchor="mm",
        stroke_width=stroke,
        stroke_fill=(0,0,0,225),
    )


def _rivalidade_obter_badge_layout1(team_id):
    """
    Tenta obter o escudo oficial.
    Primeiro usa a funcao/caching ja existente no sistema.
    Se necessario, tenta a URL temporaria existente.
    """

    if not team_id:
        return None

    try:
        badge=team_badge(
            team_id,
            Path(
                "/tmp/xui-rivalidade-badges"
            )
        )

        if badge is not None:
            return badge.convert("RGBA")

    except Exception as exc:
        print(
            "[LAYOUT1_BADGE_CACHE_ERRO]",
            team_id,
            repr(exc),
            flush=True,
        )

    try:
        url=_url_badge_temporaria(
            team_id
        )

        req=urllib.request.Request(
            url,
            headers={
                "User-Agent":
                    "XUI-Gestor-Rivalidade/1.0"
            },
            method="GET",
        )

        with urllib.request.urlopen(
            req,
            timeout=15
        ) as resposta:
            raw=resposta.read(
                2*1024*1024
            )

        if not raw:
            return None

        with Image.open(
            io.BytesIO(raw)
        ) as im:
            return im.convert(
                "RGBA"
            )

    except Exception as exc:
        print(
            "[LAYOUT1_BADGE_URL_ERRO]",
            team_id,
            repr(exc),
            flush=True,
        )

    return None


def _rivalidade_colar_badge_layout1(
    base,
    badge,
    caixa,
):
    """
    Cola apenas o escudo original sobre a area branca
    existente no layout, sem criar outro circulo ou placa.
    """

    if badge is None:
        return False

    badge=badge.copy().convert(
        "RGBA"
    )

    try:
        alpha=badge.getchannel(
            "A"
        )

        bbox=alpha.getbbox()

        if bbox:
            badge=badge.crop(
                bbox
            )

    except Exception:
        pass

    x0,y0,x1,y1=caixa

    largura=max(
        1,
        x1-x0
    )

    altura=max(
        1,
        y1-y0
    )

    badge.thumbnail(
        (
            int(largura*0.82),
            int(altura*0.82),
        ),
        Image.Resampling.LANCZOS,
    )

    x=int(
        x0
        +(largura-badge.width)/2
    )

    y=int(
        y0
        +(altura-badge.height)/2
    )

    base.alpha_composite(
        badge,
        (
            x,
            y,
        )
    )

    return True


def _gerar_rivalidade_layout1_deterministico(
    games,
    config,
    day,
    modelo,
    destino,
):
    """
    Renderizador especifico para o Layout 1.

    A arte do Canva fica intacta.
    Somente os campos variaveis sao preenchidos por codigo.
    """

    if not games:
        raise RuntimeError(
            "Nenhum jogo recebido para o Layout 1."
        )

    jogo=games[0]

    with Image.open(
        modelo
    ) as original:
        base=original.convert(
            "RGBA"
        )

    # Layout padronizado pelo sistema.
    if base.size != (
        1080,
        1920,
    ):
        base=base.resize(
            (
                1080,
                1920,
            ),
            Image.Resampling.LANCZOS,
        )

    draw=ImageDraw.Draw(
        base
    )

    liga=_rivalidade_valor_texto(
        jogo.get(
            "league"
        )
    )

    time_casa=_rivalidade_valor_texto(
        jogo.get(
            "home"
        )
    )

    time_visitante=_rivalidade_valor_texto(
        jogo.get(
            "away"
        )
    )

    horario=_rivalidade_valor_texto(
        jogo.get(
            "time"
        )
    )

    canais=_rivalidade_valor_texto(
        jogo.get(
            "channels"
        )
    )

    home_id=jogo.get(
        "home_id"
    )

    away_id=jogo.get(
        "away_id"
    )

    print(
        "[RIVALIDADE_LAYOUT1_DADOS]",
        "liga=",
        liga,
        "home=",
        time_casa,
        "away=",
        time_visitante,
        "home_id=",
        home_id,
        "away_id=",
        away_id,
        "horario=",
        horario,
        "canais=",
        canais,
        flush=True,
    )

    # ---------------------------------------------------------
    # POSICOES MAPEADAS NO TEMPLATE 1080 x 1920
    # ---------------------------------------------------------

    CAIXA_LIGA=(
        155,
        805,
        925,
        895,
    )

    CAIXA_BADGE_CASA=(
        145,
        955,
        390,
        1190,
    )

    CAIXA_BADGE_VISITANTE=(
        690,
        955,
        935,
        1190,
    )

    CAIXA_TIME_CASA=(
        55,
        1218,
        455,
        1300,
    )

    CAIXA_TIME_VISITANTE=(
        625,
        1218,
        1025,
        1300,
    )

    CAIXA_HORARIO=(
        290,
        1360,
        960,
        1490,
    )

    CAIXA_CANAIS=(
        170,
        1520,
        910,
        1588,
    )

    # Liga.
    _rivalidade_texto_centralizado(
        base,
        draw,
        liga,
        CAIXA_LIGA,
        52,
        18,
        3,
    )

    # Nomes dos clubes.
    _rivalidade_texto_centralizado(
        base,
        draw,
        time_casa,
        CAIXA_TIME_CASA,
        48,
        16,
        3,
    )

    _rivalidade_texto_centralizado(
        base,
        draw,
        time_visitante,
        CAIXA_TIME_VISITANTE,
        48,
        16,
        3,
    )

    # Horario.
    _rivalidade_texto_centralizado(
        base,
        draw,
        horario,
        CAIXA_HORARIO,
        72,
        26,
        3,
    )

    # Canais.
    _rivalidade_texto_centralizado(
        base,
        draw,
        canais,
        CAIXA_CANAIS,
        34,
        15,
        2,
    )

    # Escudos oficiais.
    badge_casa=_rivalidade_obter_badge_layout1(
        home_id
    )

    badge_visitante=_rivalidade_obter_badge_layout1(
        away_id
    )

    ok_casa=_rivalidade_colar_badge_layout1(
        base,
        badge_casa,
        CAIXA_BADGE_CASA,
    )

    ok_visitante=_rivalidade_colar_badge_layout1(
        base,
        badge_visitante,
        CAIXA_BADGE_VISITANTE,
    )

    print(
        "[RIVALIDADE_LAYOUT1_BADGES]",
        "casa=",
        ok_casa,
        "visitante=",
        ok_visitante,
        flush=True,
    )

    Path(
        destino
    ).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    base.convert(
        "RGB"
    ).save(
        destino,
        "PNG",
        optimize=True,
    )

    # Mantem o comportamento que ja existe:
    # logo configurada pelo cliente e aplicada no topo.
    _aplicar_logo_config(
        destino,
        config
    )

    print(
        "[RIVALIDADE_LAYOUT1_OK]",
        destino,
        flush=True,
    )

    return destino





# ATUALIZE RIVALIDADE LAYOUT2 DETERMINISTICO V1

def _rivalidade_teko_layout2(
    draw,
    texto,
    caixa,
    tamanho_max,
    tamanho_min=15,
):
    fonte_path=Path(
        "/opt/xui-gestor-teste/xui-gestor/"
        "service/media_fonts/Teko-Bold.otf"
    )

    if not fonte_path.is_file():
        raise RuntimeError(
            "Teko-Bold.otf nao encontrada."
        )

    x0,y0,x1,y1=caixa

    largura=x1-x0
    altura=y1-y0

    for tamanho in range(
        int(tamanho_max),
        int(tamanho_min)-1,
        -1,
    ):
        fonte=ImageFont.truetype(
            str(fonte_path),
            tamanho
        )

        box=draw.textbbox(
            (0,0),
            texto,
            font=fonte
        )

        tw=box[2]-box[0]
        th=box[3]-box[1]

        if (
            tw <= largura-12
            and
            th <= altura-6
        ):
            return fonte

    return ImageFont.truetype(
        str(fonte_path),
        int(tamanho_min)
    )


def _rivalidade_texto_layout2(
    draw,
    texto,
    caixa,
    tamanho,
    cor,
    tamanho_min,
):
    if not texto:
        return

    fonte=_rivalidade_teko_layout2(
        draw,
        texto,
        caixa,
        tamanho,
        tamanho_min,
    )

    x0,y0,x1,y1=caixa

    draw.text(
        (
            (x0+x1)//2,
            (y0+y1)//2,
        ),
        texto,
        font=fonte,
        fill=cor,
        anchor="mm",
    )


def _gerar_rivalidade_layout2_deterministico(
    games,
    config,
    day,
    modelo,
    destino,
):
    if not games:
        raise RuntimeError(
            "Nenhum jogo recebido para Layout 2."
        )

    jogo=games[0]

    with Image.open(modelo) as original:
        base=original.convert("RGBA")

    if base.size != (1080,1920):
        base=base.resize(
            (1080,1920),
            Image.Resampling.LANCZOS
        )

    draw=ImageDraw.Draw(base)

    liga=_rivalidade_valor_texto(
        jogo.get("league")
    )

    casa=_rivalidade_valor_texto(
        jogo.get("home")
    )

    visitante=_rivalidade_valor_texto(
        jogo.get("away")
    )

    horario=_rivalidade_valor_texto(
        jogo.get("time")
    )

    canais=_rivalidade_valor_texto(
        jogo.get("channels")
    )

    home_id=jogo.get("home_id")
    away_id=jogo.get("away_id")

    print(
        "[RIVALIDADE_LAYOUT2_DADOS]",
        "liga=",liga,
        "home=",casa,
        "away=",visitante,
        "home_id=",home_id,
        "away_id=",away_id,
        "horario=",horario,
        "canais=",canais,
        flush=True,
    )

    # =====================================================
    # POSICOES DO LAYOUT 2 EM 1080 x 1920
    # =====================================================

    CAIXA_LIGA=(
        125, 810,
        955, 925,
    )

    CAIXA_ESCUDO_CASA=(
        115, 935,
        390, 1195,
    )

    CAIXA_ESCUDO_VISITANTE=(
        690, 935,
        965, 1195,
    )

    CAIXA_TIME_CASA=(
        60, 1200,
        435, 1288,
    )

    CAIXA_TIME_VISITANTE=(
        635, 1200,
        1010, 1288,
    )

    CAIXA_HORARIO=(
        320, 1315,
        1005, 1428,
    )

    CAIXA_CANAIS=(
        280, 1430,
        810, 1480,
    )

    LARANJA=(255,122,26,255)
    BRANCO=(255,255,255,255)
    PRETO=(0,0,0,255)

    # Canva 941px -> render final 1080px:
    # 66.5 = ~76px
    # 39   = ~45px
    # 54   = ~62px
    # 27   = ~31px

    _rivalidade_texto_layout2(
        draw,
        liga,
        CAIXA_LIGA,
        76,
        LARANJA,
        25,
    )

    _rivalidade_texto_layout2(
        draw,
        casa,
        CAIXA_TIME_CASA,
        45,
        BRANCO,
        18,
    )

    _rivalidade_texto_layout2(
        draw,
        visitante,
        CAIXA_TIME_VISITANTE,
        45,
        BRANCO,
        18,
    )

    _rivalidade_texto_layout2(
        draw,
        horario,
        CAIXA_HORARIO,
        62,
        PRETO,
        28,
    )

    _rivalidade_texto_layout2(
        draw,
        canais,
        CAIXA_CANAIS,
        31,
        LARANJA,
        14,
    )

    badge_casa=_rivalidade_obter_badge_layout1(
        home_id
    )

    badge_visitante=_rivalidade_obter_badge_layout1(
        away_id
    )

    ok_casa=_rivalidade_colar_badge_layout1(
        base,
        badge_casa,
        CAIXA_ESCUDO_CASA,
    )

    ok_visitante=_rivalidade_colar_badge_layout1(
        base,
        badge_visitante,
        CAIXA_ESCUDO_VISITANTE,
    )

    print(
        "[RIVALIDADE_LAYOUT2_BADGES]",
        "casa=",ok_casa,
        "visitante=",ok_visitante,
        flush=True,
    )

    Path(destino).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    base.convert("RGB").save(
        destino,
        "PNG",
        optimize=True
    )

    _aplicar_logo_config(
        destino,
        config
    )

    print(
        "[RIVALIDADE_LAYOUT2_OK]",
        destino,
        flush=True,
    )

    return destino





# ATUALIZE RIVALIDADE LAYOUT3 DETERMINISTICO V1

def _layout3_font(
    caminho,
    tamanho
):
    return ImageFont.truetype(
        str(caminho),
        int(tamanho)
    )


def _layout3_fit(
    draw,
    texto,
    caixa,
    caminho,
    tamanho_max,
    tamanho_min=14,
    stroke=0,
):
    x0,y0,x1,y1=caixa
    largura=x1-x0
    altura=y1-y0

    for tamanho in range(
        int(tamanho_max),
        int(tamanho_min)-1,
        -1
    ):
        fonte=_layout3_font(
            caminho,
            tamanho
        )

        box=draw.textbbox(
            (0,0),
            texto,
            font=fonte,
            stroke_width=stroke,
        )

        tw=box[2]-box[0]
        th=box[3]-box[1]

        if (
            tw <= largura-10
            and
            th <= altura-6
        ):
            return fonte

    return _layout3_font(
        caminho,
        tamanho_min
    )


def _layout3_texto(
    draw,
    texto,
    caixa,
    caminho,
    tamanho,
    cor,
    tamanho_min=14,
    stroke=0,
    stroke_fill=(0,0,0,255),
):
    if not texto:
        return

    fonte=_layout3_fit(
        draw,
        texto,
        caixa,
        caminho,
        tamanho,
        tamanho_min,
        stroke,
    )

    x0,y0,x1,y1=caixa

    draw.text(
        (
            (x0+x1)//2,
            (y0+y1)//2,
        ),
        texto,
        font=fonte,
        fill=cor,
        anchor="mm",
        stroke_width=stroke,
        stroke_fill=stroke_fill,
    )


def _layout3_liga_duas_cores(
    draw,
    texto,
    caixa,
):
    """
    Imita o estilo do Canva:
    parte inicial branca + ultima palavra amarela.
    """

    if not texto:
        return

    caminho=Path(
        "/opt/xui-gestor-teste/xui-gestor/"
        "service/media_fonts/Knewave-Regular.ttf"
    )

    palavras=texto.strip().split()

    if len(palavras)<=1:
        primeira=""
        ultima=texto.strip()
    else:
        primeira=" ".join(
            palavras[:-1]
        )+" "
        ultima=palavras[-1]

    x0,y0,x1,y1=caixa

    largura=x1-x0
    altura=y1-y0

    fonte=None

    for tamanho in range(
        95,
        27,
        -1
    ):
        tentativa=ImageFont.truetype(
            str(caminho),
            tamanho
        )

        b1=draw.textbbox(
            (0,0),
            primeira,
            font=tentativa
        )

        b2=draw.textbbox(
            (0,0),
            ultima,
            font=tentativa
        )

        w1=b1[2]-b1[0]
        w2=b2[2]-b2[0]

        h=max(
            b1[3]-b1[1],
            b2[3]-b2[1]
        )

        if (
            w1+w2 <= largura-12
            and
            h <= altura-6
        ):
            fonte=tentativa
            break

    if fonte is None:
        fonte=ImageFont.truetype(
            str(caminho),
            28
        )

    b1=draw.textbbox(
        (0,0),
        primeira,
        font=fonte
    )
    b2=draw.textbbox(
        (0,0),
        ultima,
        font=fonte
    )

    w1=b1[2]-b1[0]
    w2=b2[2]-b2[0]

    total=w1+w2

    inicio=((x0+x1)-total)//2
    cy=(y0+y1)//2

    if primeira:
        draw.text(
            (inicio,cy),
            primeira,
            font=fonte,
            fill=(255,255,255,255),
            anchor="lm",
        )

    draw.text(
        (inicio+w1,cy),
        ultima,
        font=fonte,
        fill=(255,211,25,255),
        anchor="lm",
    )


def _gerar_rivalidade_layout3_deterministico(
    games,
    config,
    day,
    modelo,
    destino,
):
    if not games:
        raise RuntimeError(
            "Nenhum jogo recebido para Layout 3."
        )

    jogo=games[0]

    with Image.open(modelo) as original:
        base=original.convert("RGBA")

    if base.size != (1080,1920):
        base=base.resize(
            (1080,1920),
            Image.Resampling.LANCZOS
        )

    draw=ImageDraw.Draw(base)

    knewave=Path(
        "/opt/xui-gestor-teste/xui-gestor/"
        "service/media_fonts/Knewave-Regular.ttf"
    )

    saira=Path(
        "/opt/xui-gestor-teste/xui-gestor/"
        "service/media_fonts/SairaCondensed-Bold.ttf"
    )

    liga=_rivalidade_valor_texto(
        jogo.get("league")
    )

    casa=_rivalidade_valor_texto(
        jogo.get("home")
    )

    visitante=_rivalidade_valor_texto(
        jogo.get("away")
    )

    horario=_rivalidade_valor_texto(
        jogo.get("time")
    )

    canais=_rivalidade_valor_texto(
        jogo.get("channels")
    )

    home_id=jogo.get("home_id")
    away_id=jogo.get("away_id")

    print(
        "[RIVALIDADE_LAYOUT3_DADOS]",
        "liga=",liga,
        "home=",casa,
        "away=",visitante,
        "home_id=",home_id,
        "away_id=",away_id,
        "horario=",horario,
        "canais=",canais,
        flush=True,
    )

    # ======================================================
    # POSICOES DO LAYOUT 3 - 1080 x 1920
    # Primeiro teste. Depois ajustamos pixel a pixel.
    # ======================================================

    CAIXA_LIGA=(
        145,
        820,
        935,
        955,
    )

    CAIXA_ESCUDO_CASA=(
        115,
        955,
        405,
        1280,
    )

    CAIXA_ESCUDO_VISITANTE=(
        675,
        955,
        965,
        1280,
    )

    CAIXA_TIME_CASA=(
        90,
        1188,
        430,
        1268,
    )

    CAIXA_TIME_VISITANTE=(
        650,
        1188,
        990,
        1268,
    )

    CAIXA_HORARIO=(
        320,
        1328,
        920,
        1448,
    )

    CAIXA_CANAIS=(
        150,
        1490,
        930,
        1568,
    )

    CAIXA_LABEL_CANAIS=(
        170,
        1570,
        910,
        1628,
    )

    AZUL_ESCURO=(
        5,
        18,
        55,
        255,
    )

    BRANCO=(
        255,
        255,
        255,
        255,
    )

    PRETO=(
        8,
        8,
        8,
        255,
    )

    # Liga:
    # Canva 82,7 -> ~95 px em 1080x1920.
    _layout3_liga_duas_cores(
        draw,
        liga,
        CAIXA_LIGA,
    )

    # Times:
    # Canva 45,4 -> ~52 px.
    _layout3_texto(
        draw,
        casa,
        CAIXA_TIME_CASA,
        knewave,
        52,
        AZUL_ESCURO,
        20,
    )

    _layout3_texto(
        draw,
        visitante,
        CAIXA_TIME_VISITANTE,
        knewave,
        52,
        AZUL_ESCURO,
        20,
    )

    # Horario:
    # Agora fica DENTRO da caixa azul.
    _layout3_texto(
        draw,
        horario,
        CAIXA_HORARIO,
        saira,
        52,
        BRANCO,
        24,
        2,
        PRETO,
    )

    # Canais reais:
    # Ficam na caixa escura acima da faixa amarela.
    _layout3_texto(
        draw,
        canais if canais else "",
        CAIXA_CANAIS,
        saira,
        31,
        BRANCO,
        15,
        1,
        PRETO,
    )

    # Texto fixo da faixa amarela.
    _layout3_texto(
        draw,
        "CANAIS ONDE OS JOGOS VAO PASSAR",
        CAIXA_LABEL_CANAIS,
        saira,
        27,
        PRETO,
        14,
    )

    badge_casa=_rivalidade_obter_badge_layout1(
        home_id
    )

    badge_visitante=_rivalidade_obter_badge_layout1(
        away_id
    )

    ok_casa=_rivalidade_colar_badge_layout1(
        base,
        badge_casa,
        CAIXA_ESCUDO_CASA,
    )

    ok_visitante=_rivalidade_colar_badge_layout1(
        base,
        badge_visitante,
        CAIXA_ESCUDO_VISITANTE,
    )

    print(
        "[RIVALIDADE_LAYOUT3_BADGES]",
        "casa=",ok_casa,
        "visitante=",ok_visitante,
        flush=True,
    )

    Path(destino).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    base.convert("RGB").save(
        destino,
        "PNG",
        optimize=True
    )

    _aplicar_logo_config(
        destino,
        config
    )

    print(
        "[RIVALIDADE_LAYOUT3_OK]",
        destino,
        flush=True,
    )

    return destino





# ATUALIZE RIVALIDADE PADRAO UNICO V1

def _rivalidade_padrao_canais(valor):
    if valor is None:
        return ""

    if isinstance(valor, str):
        return valor.strip()

    if isinstance(valor, dict):
        for chave in (
            "name",
            "nome",
            "channel",
            "canal",
            "title",
        ):
            texto=valor.get(chave)
            if texto:
                return str(texto).strip()

        return ""

    if isinstance(valor, (list, tuple, set)):
        saida=[]

        for item in valor:
            texto=_rivalidade_padrao_canais(item)

            if (
                texto
                and texto not in saida
            ):
                saida.append(texto)

        return " • ".join(saida)

    return str(valor).strip()


def _rivalidade_padrao_fonte_ajustada(
    draw,
    texto,
    caixa,
    caminho,
    tamanho_max,
    tamanho_min,
    stroke=0,
):
    x0,y0,x1,y1=caixa

    largura=x1-x0
    altura=y1-y0

    texto=str(texto or "").strip()

    for tamanho in range(
        int(tamanho_max),
        int(tamanho_min)-1,
        -1
    ):
        fonte=ImageFont.truetype(
            str(caminho),
            tamanho
        )

        bbox=draw.textbbox(
            (0,0),
            texto,
            font=fonte,
            stroke_width=stroke,
        )

        tw=bbox[2]-bbox[0]
        th=bbox[3]-bbox[1]

        if (
            tw <= largura-12
            and
            th <= altura-8
        ):
            return fonte

    return ImageFont.truetype(
        str(caminho),
        int(tamanho_min)
    )


def _rivalidade_padrao_texto(
    draw,
    texto,
    caixa,
    caminho,
    tamanho_max,
    tamanho_min,
    cor=(255,255,255,255),
    stroke=0,
    stroke_fill=(0,0,0,255),
):
    texto=str(texto or "").strip()

    if not texto:
        return

    fonte=_rivalidade_padrao_fonte_ajustada(
        draw,
        texto,
        caixa,
        caminho,
        tamanho_max,
        tamanho_min,
        stroke,
    )

    bbox=draw.textbbox(
        (0,0),
        texto,
        font=fonte,
        stroke_width=stroke,
    )

    tw=bbox[2]-bbox[0]
    th=bbox[3]-bbox[1]

    x0,y0,x1,y1=caixa

    x=x0+((x1-x0)-tw)/2-bbox[0]
    y=y0+((y1-y0)-th)/2-bbox[1]

    draw.text(
        (x,y),
        texto,
        font=fonte,
        fill=cor,
        stroke_width=stroke,
        stroke_fill=stroke_fill,
    )


def _gerar_rivalidade_padrao_unico(
    games,
    config,
    day,
    modelo,
    destino,
):
    if not games:
        raise RuntimeError(
            "Nenhum jogo recebido para Rivalidade."
        )

    jogo=games[0]

    with Image.open(modelo) as im:
        base=im.convert("RGBA")

    if base.size != (1080,1920):
        base=base.resize(
            (1080,1920),
            Image.Resampling.LANCZOS
        )

    draw=ImageDraw.Draw(base)

    home=_rivalidade_valor_texto(
        jogo.get("home")
    )

    away=_rivalidade_valor_texto(
        jogo.get("away")
    )

    horario=_rivalidade_valor_texto(
        jogo.get("time")
    )

    canais=_rivalidade_padrao_canais(
        jogo.get("channels")
    )

    home_id=jogo.get("home_id")
    away_id=jogo.get("away_id")

    print(
        "[RIVALIDADE_PADRAO_DADOS]",
        "home=",home,
        "away=",away,
        "home_id=",home_id,
        "away_id=",away_id,
        "horario=",horario,
        "canais=",canais,
        flush=True,
    )

    # ======================================================
    # MAPA FIXO 1080 x 1920
    # TODOS OS NOVOS BANNERS DEVEM USAR ESTAS POSICOES.
    # ======================================================

    # Interior dos dois circulos.
    ESCUDO_A=(
        105,
        830,
        455,
        1185,
    )

    ESCUDO_B=(
        625,
        830,
        975,
        1185,
    )

    # Nomes abaixo de cada circulo.
    NOME_A=(
        35,
        1215,
        510,
        1315,
    )

    NOME_B=(
        570,
        1215,
        1045,
        1315,
    )

    # Valor do horario dentro do quadrado central.
    HORARIO=(
        430,
        1430,
        650,
        1585,
    )

    # Nome do canal na parte direita da barra.
    CANAL=(
        650,
        1450,
        1020,
        1575,
    )

    TEAM_FONT=Path(
        "/opt/xui-gestor-teste/xui-gestor/"
        "service/media_fonts/DejaVuSans-Bold.ttf"
    )

    ANTON=Path(
        "/opt/xui-gestor-teste/xui-gestor/"
        "service/media_fonts/Anton-Regular.ttf"
    )

    # ======================================================
    # ESCUDOS
    # ======================================================

    badge_a=_rivalidade_obter_badge_layout1(
        home_id
    )

    badge_b=_rivalidade_obter_badge_layout1(
        away_id
    )

    ok_a=_rivalidade_colar_badge_layout1(
        base,
        badge_a,
        ESCUDO_A,
    )

    ok_b=_rivalidade_colar_badge_layout1(
        base,
        badge_b,
        ESCUDO_B,
    )

    print(
        "[RIVALIDADE_PADRAO_ESCUDOS]",
        "A=",ok_a,
        "B=",ok_b,
        flush=True,
    )

    # ======================================================
    # NOMES DOS TIMES
    # ======================================================

    _rivalidade_padrao_texto(
        draw,
        home.upper(),
        NOME_A,
        TEAM_FONT,
        46,
        24,
        (255,255,255,255),
        2,
        (0,0,0,220),
    )

    _rivalidade_padrao_texto(
        draw,
        away.upper(),
        NOME_B,
        TEAM_FONT,
        46,
        24,
        (255,255,255,255),
        2,
        (0,0,0,220),
    )

    # ======================================================
    # HORARIO
    # ======================================================

    _rivalidade_padrao_texto(
        draw,
        horario,
        HORARIO,
        ANTON,
        62,
        36,
        (255,255,255,255),
        2,
        (0,0,0,255),
    )

    # ======================================================
    # CANAL
    # Se channels vier vazio, fica vazio.
    # ======================================================

    _rivalidade_padrao_texto(
        draw,
        canais.upper(),
        CANAL,
        ANTON,
        40,
        20,
        (255,255,255,255),
        2,
        (0,0,0,255),
    )

    Path(destino).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    base.convert("RGB").save(
        destino,
        "PNG",
        optimize=True
    )

    # Logo do cliente continua sendo aplicada
    # automaticamente pelo sistema.
    _aplicar_logo_config(
        destino,
        config
    )

    print(
        "[RIVALIDADE_PADRAO_OK]",
        destino,
        flush=True,
    )

    return destino





# ATUALIZE CANVA RIVALIDADE V1
# ATUALIZE CANVA MULTIMODEL V3

CANVA_BRIDGE_INTERNAL_URL=(
    "http://127.0.0.1:8775"
    "/api/internal/generate"
)

CANVA_INTERNAL_KEY_FILE=Path(
    "/etc/canva-bridge-internal.key"
)


def _canva_canais(valor):
    import re
    import unicodedata

    if not valor:
        return "TRANSMISSÃO NÃO CONFIRMADA"

    if isinstance(valor, list):
        itens = valor
    elif isinstance(valor, str):
        itens = re.split(r"\\s*[•|;,]\\s*", valor)
    else:
        itens = [valor]

    canais = []
    vistos = set()

    for item in itens:
        if isinstance(item, dict):
            nome = (
                item.get("name")
                or item.get("nome")
                or item.get("channel")
                or item.get("canal")
                or ""
            )
        else:
            nome = item

        nome = re.sub(r"\\s+", " ", str(nome or "")).strip()
        chave = unicodedata.normalize("NFKD", nome)
        chave = "".join(
            c for c in chave
            if not unicodedata.combining(c)
        ).upper()

        if "CAZETV" in chave or "CAZE TV" in chave:
            nome = "CAZETV"
        elif "DISNEY" in chave and "PREMIUM" in chave:
            nome = "DISNEY+"
        else:
            nome = nome.upper()

        if nome and nome not in vistos:
            vistos.add(nome)
            canais.append(nome)

    if not canais:
        return "TRANSMISSÃO NÃO CONFIRMADA"

    canais = canais[:2]
    resultado = "  ".join(canais)

    # Mantem o texto dentro dos cards menores.
    if len(resultado) > 38 and len(canais) > 1:
        resultado = canais[0]

    return resultado



# ATUALIZE CANVA NORMALIZE 1080x1920 V1
def _canva_normalizar_png(raw):

    try:

        with Image.open(
            io.BytesIO(raw)
        ) as im:

            im.load()

            largura,altura=im.size

            if (
                largura==1080
                and
                altura==1920
            ):
                return raw

            # Alguns designs Canva utilizam dimensoes
            # internas fracionarias e exportam 1 ou 2
            # pixels diferentes de 1920.
            if (
                largura==1080
                and
                1918 <= altura <= 1922
            ):

                if "A" in im.getbands():
                    im=im.convert("RGBA")
                else:
                    im=im.convert("RGB")

                try:
                    filtro=Image.Resampling.LANCZOS
                except AttributeError:
                    filtro=Image.LANCZOS

                im=im.resize(
                    (1080,1920),
                    filtro
                )

                buffer=io.BytesIO()

                im.save(
                    buffer,
                    format="PNG"
                )

                normalizado=buffer.getvalue()

                print(
                    "[CANVA_RENDER] tamanho normalizado "
                    f"{largura}x{altura} -> 1080x1920",
                    flush=True
                )

                return normalizado

            raise RuntimeError(
                "Canva retornou tamanho inesperado: "
                f"{largura}x{altura}"
            )

    except RuntimeError:
        raise

    except Exception as exc:

        raise RuntimeError(
            "Nao foi possivel normalizar PNG Canva."
        ) from exc



def _canva_nome_liga(jogo):
    liga_id = jogo.get("league_id")

    try:
        liga_id = int(liga_id)
    except (TypeError, ValueError):
        liga_id = None

    nomes = {
        71: "BRASILEIRÃO SÉRIE A",
        72: "BRASILEIRÃO SÉRIE B",
        239: "PRIMERA A - COLÔMBIA",
    }

    nome = str(jogo.get("league") or "FUTEBOL").strip()

    if liga_id in nomes:
        return nomes[liga_id]

    return nome.upper()




def _canva_nome_time(nome):
    import re
    return re.sub(r"\s+", " ", str(nome or "")).strip().upper()


def _canva_horario(valor):
    import re

    valor = str(valor or "").strip()

    if not re.fullmatch(
        r"(?:[01]\d|2[0-3]):[0-5]\d",
        valor
    ):
        raise ValueError("Horário inválido para o Canva")

    return valor


def _gerar_rivalidade_canva(
    games,
    config,
    day,
    destino
):

    if len(games)!=1:
        raise RuntimeError(
            "O modelo Canva Rivalidade aceita "
            "um jogo por banner."
        )

    jogo=games[0]

    home_id=jogo.get("home_id")
    away_id=jogo.get("away_id")

    if not home_id or not away_id:
        raise RuntimeError(
            "O jogo nao possui IDs dos escudos."
        )

    try:
        home_id=int(home_id)
        away_id=int(away_id)
    except Exception:
        raise RuntimeError(
            "IDs dos times invalidos."
        )

    if not CANVA_INTERNAL_KEY_FILE.is_file():
        raise RuntimeError(
            "Integracao interna Canva nao configurada."
        )

    key=CANVA_INTERNAL_KEY_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if not key:
        raise RuntimeError(
            "Chave interna Canva vazia."
        )

    payload={
        "model_id":
            int(
                config.get(
                    "selected_model_id"
                )
                or 0
            ),
        "liga":
            str(
                _canva_nome_liga(jogo)
                or "FUTEBOL"
            ),
        "time_casa":
            str(
                _canva_nome_time(jogo.get("home"))
                or ""
            ),
        "time_visitante":
            str(
                _canva_nome_time(jogo.get("away"))
                or ""
            ),
        "horario":
            str(
                _canva_horario(jogo.get("time"))
                or ""
            ),
        "canais":
            _canva_canais(
                jogo.get("channels")
            ),
        "escudo_casa_url":
            (
                "https://media.api-sports.io/"
                f"football/teams/{home_id}.png"
            ),
        "escudo_visitante_url":
            (
                "https://media.api-sports.io/"
                f"football/teams/{away_id}.png"
            ),
    }

    destino=Path(destino)

    destino.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print(
        "[CANVA_RENDER] iniciando "
        f'{payload["time_casa"]} x '
        f'{payload["time_visitante"]}',
        flush=True
    )

    with httpx.Client(
        timeout=240,
        trust_env=False
    ) as client:

        response=client.post(
            CANVA_BRIDGE_INTERNAL_URL,
            headers={
                "X-Canva-Internal-Key":
                    key
            },
            json=payload
        )

    if response.status_code != 200:

        try:
            detalhe=response.json()
        except Exception:
            detalhe=response.text[:500]

        raise RuntimeError(
            "Falha na geracao Canva: "
            +str(detalhe)[:700]
        )

    raw=response.content

    raw=_canva_normalizar_png(
        raw
    )

    if (
        not raw.startswith(
            b"\x89PNG\r\n\x1a\n"
        )
        or
        len(raw)>30*1024*1024
    ):
        raise RuntimeError(
            "Canva retornou arquivo PNG invalido."
        )

    try:

        with Image.open(
            io.BytesIO(raw)
        ) as check:

            check.verify()

        with Image.open(
            io.BytesIO(raw)
        ) as check:

            if check.size != (1080,1920):
                raise RuntimeError(
                    "Canva retornou tamanho inesperado: "
                    +str(check.size)
                )

    except RuntimeError:
        raise

    except Exception as exc:
        raise RuntimeError(
            "Nao foi possivel validar o PNG Canva."
        ) from exc

    temporario=destino.with_name(
        destino.name+".tmp"
    )

    temporario.write_bytes(raw)
    temporario.replace(destino)

    # Aplica a logo cadastrada no WEBSTREAM.
    _aplicar_logo_config(destino, config)

    print(
        "[CANVA_RENDER] concluido "
        +destino.name,
        flush=True
    )

    return True



# WEBSTREAM CANVA MIX5 INTEGRACAO V1
def _gerar_mix_canva(games, config, day, destino):
    if not 1 <= len(games) <= 5:
        raise RuntimeError(
            "O modelo Canva MIX aceita de 1 a 5 partidas."
        )

    if not CANVA_INTERNAL_KEY_FILE.is_file():
        raise RuntimeError(
            "Chave interna Canva nao configurada."
        )

    key = CANVA_INTERNAL_KEY_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if not key:
        raise RuntimeError("Chave interna Canva vazia.")

    modelos = []

    for jogo in games:
        try:
            home_id = int(jogo.get("home_id"))
            away_id = int(jogo.get("away_id"))

            if home_id <= 0 or away_id <= 0:
                raise ValueError("ID nao positivo")
        except (ValueError, TypeError):
            raise RuntimeError(
                "Uma partida nao possui IDs validos "
                "para os escudos."
            )

        modelos.append({
            "liga": str(
                _canva_nome_liga(jogo) or "FUTEBOL"
            ),
            "time_casa": str(
                _canva_nome_time(jogo.get("home")) or ""
            ),
            "time_visitante": str(
                _canva_nome_time(jogo.get("away")) or ""
            ),
            "horario": str(
                _canva_horario(jogo.get("time")) or ""
            ),
            "canais": _canva_canais(
                jogo.get("channels")
            ),
            "escudo_casa_url": (
                "https://media.api-sports.io/"
                f"football/teams/{home_id}.png"
            ),
            "escudo_visitante_url": (
                "https://media.api-sports.io/"
                f"football/teams/{away_id}.png"
            ),
        })

    from datetime import date as _mix_date, datetime as _mix_datetime

    if isinstance(day, (_mix_date, _mix_datetime)):
        data = day.strftime("%Y-%m-%d")
    else:
        data = str(day)[:10]

    payload = {
        "model_id": int(
            config.get("selected_model_id") or 0
        ),
        "date": data,
        "games": modelos,
    }

    if payload["model_id"] not in range(1, 6):
        raise RuntimeError("Modelo MIX invalido.")

    url = CANVA_BRIDGE_INTERNAL_URL.rstrip("/")

    if not url.endswith("/generate"):
        raise RuntimeError(
            "Endereco do Canva Bridge inesperado."
        )

    url = url[:-len("/generate")] + "/generate-mix"

    destino = Path(destino)
    destino.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    print(
        "[CANVA_MIX] iniciando "
        f'modelo={payload["model_id"]} '
        f'data={data} jogos={len(modelos)}',
        flush=True
    )

    with httpx.Client(
        timeout=900,
        trust_env=False
    ) as client:
        response = client.post(
            url,
            headers={
                "X-Canva-Internal-Key": key
            },
            json=payload,
        )

    if response.status_code != 200:
        try:
            detalhe = response.json()
        except Exception:
            detalhe = response.text[:500]

        raise RuntimeError(
            "Falha Canva MIX: " + str(detalhe)[:700]
        )

    raw = _canva_normalizar_png(response.content)

    if (
        not raw.startswith(b"\x89PNG\r\n\x1a\n")
        or len(raw) > 30 * 1024 * 1024
    ):
        raise RuntimeError("Imagem MIX invalida.")

    try:
        with Image.open(io.BytesIO(raw)) as imagem:
            imagem.verify()

        with Image.open(io.BytesIO(raw)) as imagem:
            if imagem.size != (1080, 1920):
                raise RuntimeError(
                    "Tamanho MIX incorreto: "
                    + str(imagem.size)
                )
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(
            "Nao foi possivel validar imagem MIX."
        ) from exc

    temporario = destino.with_name(
        destino.name + ".tmp"
    )

    temporario.write_bytes(raw)
    temporario.replace(destino)

    _aplicar_logo_config(destino, config)

    print(
        "[CANVA_MIX] concluido " + destino.name,
        flush=True
    )

    return True


def gerar_com_modelo_escolhido(
    games,
    config,
    day,
    destino
):

    # MIX Canva: cinco partidas no modelo selecionado.
    if (
        config.get("_modelo_categoria")
        == "banners_futebol_mix5"
        and str(config.get("selected_model_id", ""))
        in {"1", "2", "3", "4", "5"}
        and str(config.get("layout", "")).lower()
        in ("mix5", "agenda")
    ):
        return _gerar_mix_canva(
            games, config, day, destino
        )

    # Modelo 01 da categoria Rivalidade usa Canva.
    if (
        str(
            config.get(
                "_modelo_categoria",
                ""
            )
        )
        ==
        "banners_futebol_rivalidade"
        and
        str(
            config.get(
                "selected_model_id",
                ""
            )
        )
        in {
            str(i)
            for i in range(1,11)
        }
        and
        str(
            config.get(
                "layout",
                "rivalidade"
            )
        ).lower()
        in (
            "rivalidade",
            "individual",
        )
    ):

        return _gerar_rivalidade_canva(
            games,
            config,
            day,
            destino
        )

    print(
        "[IA_DEBUG] entrou gerar_com_modelo_escolhido",
        flush=True
    )

    modelo=Path(
        str(
            config.get(
                "_modelo_path",
                ""
            )
        )
    )

    capa=Path(
        str(
            config.get(
                "_capa_path",
                ""
            )
        )
    )

    print(
        "[IA_DEBUG] modelo caminho=",
        modelo,
        "existe=",
        modelo.is_file(),
        flush=True
    )

    if not modelo.is_file():

        raise RuntimeError(
            "O layout escolhido não foi encontrado."
        )

    # ==================================================
    # NOVO PADRAO UNICO DA RIVALIDADE
    # Serve para LAYOUT 1, LAYOUT 2, LAYOUT 3...
    # desde que todos mantenham as mesmas coordenadas.
    # ==================================================

    layout_deterministico=str(
        config.get(
            "layout",
            "rivalidade"
        )
    ).lower()

    nome_modelo=modelo.name.strip().lower()

    eh_layout_rivalidade=(
        nome_modelo.startswith("layout ")
        and nome_modelo.endswith(".png")
    )

    if (
        layout_deterministico in (
            "rivalidade",
            "individual",
        )
        and len(games)==1
        and eh_layout_rivalidade
    ):
        print(
            "[RIVALIDADE_PADRAO] "
            "usando mapeamento unico deterministico",
            flush=True
        )

        return _gerar_rivalidade_padrao_unico(
            games,
            config,
            day,
            modelo,
            destino,
        )

    env=_ler_env_seguro()

    url=env.get(
        "RAPID_IMAGE_URL",
        ""
    ).strip()

    host=env.get(
        "RAPID_IMAGE_HOST",
        ""
    ).strip()

    key=env.get(
        "RAPID_IMAGE_KEY",
        ""
    ).strip()

    if (
        not url
        or
        not host
        or
        not key
    ):

        raise RuntimeError(
            "RapidAPI de imagem não configurada."
        )

    # ATUALIZE CAPA + MODELO V3
    # O modelo continua sendo a referência estrutural principal.
    # A capa escolhida também é enviada à IA como referência
    # de identidade visual da geração.
    print(
        "[REF_DEBUG] modelo=",
        modelo,
        "existe=",
        modelo.is_file(),
        flush=True
    )

    print(
        "[IA_DEBUG] antes url modelo",
        flush=True
    )

    referencias=[
        _url_modelo_temporaria(
            modelo
        )
    ]

    # IMAGE 1 = layout mestre.
    # Em Rivalidade, IMAGE 2 e IMAGE 3 sao referencias
    # factuais de identidade dos clubes, nunca de layout.
    layout_atual=str(
        config.get(
            "layout",
            "rivalidade"
        )
    ).lower()

    badge_home=None
    badge_away=None

    if (
        layout_atual in (
            "rivalidade",
            "individual",
        )
        and len(games)==1
    ):
        jogo=games[0]

        home_id=jogo.get(
            "home_id"
        )

        away_id=jogo.get(
            "away_id"
        )

        if home_id:
            badge_home=_url_badge_temporaria(
                home_id
            )
            referencias.append(
                badge_home
            )

        if away_id:
            badge_away=_url_badge_temporaria(
                away_id
            )
            referencias.append(
                badge_away
            )

    # A geração dos JOGOS usa o modelo/layout como estrutura.
    # Badges adicionais sao somente referencias factuais
    # de identidade dos clubes.
    # A capa é processada separadamente por gerar_capa_do_dia()
    # e nunca pode ser enviada como referência para os banners.

    print(
        "[REF_DEBUG] total_referencias=",
        len(referencias),
        "modelo=",
        modelo.name,
        "capa=",
        capa.name if capa.is_file() else "ausente",
        flush=True
    )

    print(
        "[IA_DEBUG] depois url modelo",
        referencias,
        flush=True
    )

    print(
        "[REF_DEBUG] referencia criada=",
        referencias,
        flush=True
    )

    layout=(
        config.get(
            "layout",
            "rivalidade"
        )
    )

    tipo=(
        "one single match"
        if layout in (
            "rivalidade",
            "individual",
        )
        else
        "a maximum of five matches"
    )

    dados_jogos=_texto_jogos(
        games,
        day
    )

    # ATUALIZE RIVALIDADE CAMPOS MAPEADOS V1
    regras_campos_mapeados=""

    if str(layout).lower() in (
        "rivalidade",
        "individual",
    ):
        regras_campos_mapeados=(
            "RIVALIDADE TEMPLATE-FILLING MODE - ABSOLUTE RULES:\n"
            "IMAGE 1 IS A FILLABLE MASTER TEMPLATE, NOT AN INSPIRATION. "
            "Do not create another design. Do not reinterpret the poster. "
            "Do not change the positions of the existing information fields. "
            "\n\n"

            "CRITICAL PLACEHOLDER RULE: "
            "Words printed inside IMAGE 1 such as NOME DA LIGA, LIGA, "
            "CAMPEONATO, TIME A, TIME B, TIME 1, TIME 2, TIME CASA, "
            "TIME VISITANTE, ESCUDO DOS TIMES, ESCUDO TIME A, "
            "ESCUDO TIME B, ESCUDO A, ESCUDO B, HORARIO DO JOGO, "
            "HORÁRIO DO JOGO, HORARIO, HORÁRIO, DATA DO JOGO, CANAIS, "
            "CANAL, and CANAIS ONDE OS JOGOS VAO PASSAR are PLACEHOLDER "
            "LABELS ONLY. They are instructions showing WHERE real data "
            "must be inserted. THEY ARE NOT FINAL CONTENT. "
            "\n\n"

            "EVERY PLACEHOLDER LABEL MUST DISAPPEAR FROM THE FINAL IMAGE. "
            "Never leave placeholder wording visible. Never print TIME A, "
            "TIME B, NOME DA LIGA, ESCUDO DOS TIMES, HORARIO DO JOGO, "
            "CANAIS ONDE OS JOGOS VAO PASSAR or any equivalent placeholder "
            "in the finished banner. "
            "\n\n"

            "MANDATORY FIELD MAP:\n"
            "1. The league/competition placeholder in IMAGE 1 must be replaced "
            "with the EXACT league name from MATCH DATA.\n"
            "2. The first/home team name placeholder must be replaced with the "
            "EXACT HOME team name from MATCH DATA.\n"
            "3. The second/away team name placeholder must be replaced with the "
            "EXACT AWAY team name from MATCH DATA.\n"
            "4. The HOME crest placeholder must contain IMAGE 2, the official "
            "HOME team crest reference.\n"
            "5. The AWAY crest placeholder must contain IMAGE 3, the official "
            "AWAY team crest reference.\n"
            "6. The kickoff-time placeholder must be replaced with the EXACT "
            "kickoff time from MATCH DATA.\n"
            "7. A date placeholder must be replaced with the EXACT match date "
            "from MATCH DATA.\n"
            "8. The broadcast/channels placeholder must be replaced ONLY with "
            "the channels supplied in MATCH DATA. If MATCH DATA supplies no "
            "channel, remove the placeholder wording and leave that field clean.\n"
            "\n"

            "TEXT ACCURACY IS MANDATORY. "
            "Copy the HOME team name, AWAY team name, league, date, kickoff "
            "time and channels CHARACTER-FOR-CHARACTER from MATCH DATA. "
            "Do not invent spelling. Do not create fictional club names. "
            "Do not translate them. Do not abbreviate them. Do not add words. "
            "Do not replace a real team name with a visually similar invented name. "
            "\n\n"

            "CREST ACCURACY IS MANDATORY. "
            "IMAGE 2 is the HOME crest and IMAGE 3 is the AWAY crest. "
            "Place each crest ONLY in its corresponding existing crest slot. "
            "Preserve the crest identity, colors, symbols, lettering and shape "
            "as faithfully as possible. Do not invent a new crest. "
            "Do not merge the two crests. Do not swap them. "
            "Do not create a fake variation of either crest. "
            "\n\n"

            "POSITION LOCK: "
            "Use the exact visual position of each placeholder in IMAGE 1. "
            "The league stays where the league placeholder is. "
            "The HOME name stays where the first team-name placeholder is. "
            "The AWAY name stays where the second team-name placeholder is. "
            "The HOME crest stays in the HOME crest slot. "
            "The AWAY crest stays in the AWAY crest slot. "
            "The time stays in the time field. "
            "The channels stay in the channels field. "
            "Do not create duplicate fields elsewhere. "
            "\n\n"

            "BRANDING RULE: "
            "Do NOT generate a client logo and do NOT write SUA LOGO AQUI. "
            "The application adds the client's logo AFTER this AI generation. "
            "Keep the existing upper branding area visually clean and preserve "
            "its layout. If IMAGE 1 accidentally contains any logo-placeholder "
            "wording, remove that wording without inventing a logo. "
            "\n\n"

            "PLAYER RULE: "
            "If IMAGE 1 contains football players, keep the same player areas "
            "and general composition. Player imagery is decorative. "
            "Never use a player's appearance as a source for team names, league, "
            "crest, time, date or channels. MATCH DATA and IMAGE 2/IMAGE 3 are "
            "the factual sources. "
            "\n\n"

            "FINAL CHECK BEFORE RETURNING THE IMAGE: "
            "verify that no placeholder labels remain; verify the HOME name is "
            "exact; verify the AWAY name is exact; verify HOME uses IMAGE 2; "
            "verify AWAY uses IMAGE 3; verify league, date, time and channels "
            "match MATCH DATA exactly; verify no fictional team or crest was created. "
            "\n\n"
        )

        jogo_debug=games[0] if games else {}

        print(
            "[IA_MAP_DEBUG]",
            "home=", jogo_debug.get("home"),
            "away=", jogo_debug.get("away"),
            "league=", jogo_debug.get("league"),
            "date=", day,
            "time=", jogo_debug.get("time"),
            "channels=", jogo_debug.get("channels"),
            flush=True
        )

    prompt=(
        f"{regras_campos_mapeados}"
        "STRICT IMAGE EDITING TASK. "
        "IMAGE 1 IS THE MANDATORY MASTER TEMPLATE. "
        "This is NOT a request to create a new design. "
        "Edit IMAGE 1 while preserving its design as faithfully as possible. "
        "\n\n"

        "LOCKED DESIGN RULES: "
        "Keep the same background, composition, card geometry, card positions, "
        "visual hierarchy, framing, margins, spacing, decorative elements, "
        "lighting, effects, typography style, text placement, color palette, "
        "overall proportions and visual identity of IMAGE 1. "
        "Do not redesign, reinterpret, simplify, reorganize or create a "
        "different sports poster. "
        "\n\n"

        "REFERENCE HIERARCHY: "
        "IMAGE 1 is the ONLY MASTER LAYOUT AND DESIGN REFERENCE. "
        "Never use IMAGE 2 or IMAGE 3 to change composition, geometry, "
        "background, typography, spacing or design. "
        "For a single-match Rivalidade banner, when additional reference "
        "images are supplied: IMAGE 2 is the OFFICIAL HOME TEAM IDENTITY "
        "REFERENCE and IMAGE 3 is the OFFICIAL AWAY TEAM IDENTITY REFERENCE. "
        "These additional images exist ONLY as factual TEAM-ID references. "
        "IMPORTANT: IMAGE 2 and IMAGE 3 are NOT textures, shirt graphics, "
        "sponsor graphics or decorative assets. "
        "DO NOT copy, paste, redraw or place their crest onto a player's shirt. "
        "DO NOT place these reference crests anywhere merely because they were supplied. "
        "A crest may appear ONLY in an explicit crest/logo slot that already exists "
        "in IMAGE 1. Never create a new crest position. "
        "There is NO cover reference in this generation. "
        "Never transform this match banner into an opening cover. "
        "\n\n"

        "FACTUAL DATA RULES: "
        "All factual sports information must come EXCLUSIVELY from MATCH DATA "
        "provided below. Ignore team names, players, logos, dates, times, "
        "competitions, channels, scores and other factual information visible "
        "inside either reference image. "
        "\n\n"

        "ONLY replace the variable sports content required by MATCH DATA. "
        "IMAGE 1 determines exactly which visual elements are allowed. "
        "Do not introduce a type of element that does not exist in IMAGE 1. "
        "\n\n"

        "STRICT TEMPLATE ELEMENT RULES: "
        "If IMAGE 1 uses players, preserve the player positions and use player imagery "
        "for the corresponding teams. "
        "If IMAGE 1 uses team crests, preserve the crest positions and use the "
        "corresponding team crests. "
        "If IMAGE 1 does NOT contain team crests, DO NOT add team crests. "
        "If IMAGE 1 contains both players and crests, preserve both exactly in their "
        "respective positions. "
        "Never replace a player slot with a crest and never replace a crest slot "
        "with a player. "
        "\n\n"

        "MANDATORY HOME/AWAY MAPPING: "
        "For Rivalidade, the HOME team from MATCH DATA must remain in the "
        "master-template position assigned to the first/home team, and the "
        "AWAY team must remain in the position assigned to the second/away team. "
        "If IMAGE 2 is supplied, it belongs ONLY to HOME. "
        "If IMAGE 3 is supplied, it belongs ONLY to AWAY. "
        "NEVER swap IMAGE 2 and IMAGE 3 identities. "
        "NEVER use the HOME crest, shirt, colors or identity on the AWAY side. "
        "NEVER use the AWAY crest, shirt, colors or identity on the HOME side. "
        "\n\n"

        "MANDATORY COMPETITION RULE: "
        "The competition/league written in the final banner must be copied "
        "exactly from MATCH DATA. "
        "If IMAGE 1 contains a competition, championship, league or tournament "
        "text position, that position MUST be updated with the MATCH DATA league. "
        "Never retain an old competition name from IMAGE 1. "
        "Never invent, translate, abbreviate or omit the league when the master "
        "template provides a competition text position. "
        "\n\n"

        "STRICT TEAM IDENTITY RULES: "
        "Every player shown for a team must visually belong to THAT SAME TEAM. "
        "The player's shirt and shirt colors must be visually consistent with that team. "
        "PLAYER-SHIRT SAFETY RULE: do not add a crest, logo, sponsor or emblem to a "
        "player's shirt unless that exact type of element is already present on the "
        "corresponding player's shirt in IMAGE 1. "
        "Never use IMAGE 2 or IMAGE 3 as a shirt badge or shirt decoration. "
        "If reliable shirt-logo placement cannot be reproduced, prefer a clean "
        "team-colored shirt without any crest rather than inventing, duplicating or "
        "misplacing a club crest. "
        "NEVER put one club's badge on another club's shirt. "
        "NEVER put a Flamengo shirt on a Sao Paulo player, a Corinthians shirt on "
        "a Santos player, or perform any equivalent club-identity mixture. "
        "Never invent hybrid shirts, hybrid badges or altered club colors. "
        "The left/right team assignment must follow MATCH DATA and the corresponding "
        "left/right positions of IMAGE 1. "
        "\n\n"

        "PLAYER ACCURACY RULE: "
        "When IMAGE 1 requires player imagery, use a plausible current real-world "
        "player representation for the corresponding club only when the model can "
        "represent that identity reliably. "
        "Do not claim or print a player's name unless that name is explicitly supplied "
        "in MATCH DATA. "
        "Club identity and correct uniform are more important than inventing a player. "
        "\n\n"

        "Replace only teams, permitted team crests, permitted player/team imagery, "
        "competition, date, kickoff time and broadcast channel required by MATCH DATA. "
        "Everything else from IMAGE 1 must remain as visually unchanged as the "
        "image-editing model can preserve it. "
        "\n\n"

        "CRITICAL MATCH COUNT AND ANTI-DUPLICATION RULE: "
        f"This banner must contain {tipo}. "
        "Each match listed in MATCH DATA must appear EXACTLY ONCE in the final image. "
        "NEVER repeat, duplicate, clone or reuse the same match or match card. "
        "NEVER repeat a match to fill empty space or to preserve the number of cards "
        "visible in the master template. "
        "The number of match cards in the final image MUST equal the number of unique "
        "matches supplied in MATCH DATA. "
        "If MATCH DATA contains 2 matches, render exactly 2 different matches. "
        "If it contains 3, render exactly 3 different matches. "
        "If it contains 4, render exactly 4 different matches. "
        "If it contains 5, render exactly 5 different matches. "
        "When this is a single-match banner, show ONLY that one match exactly once. "
        "Before finalizing the image, verify that every supplied match appears once "
        "and that NO match appears twice. "
        "\n\n"

        "DO NOT invent any team, competition, date, kickoff time, channel, "
        "score or match. Do not copy outdated factual information from the "
        "reference images. "
        "\n\n"

        "MATCH DATA - THIS IS THE ONLY SOURCE OF TRUTH:\n"
        f"{dados_jogos}"
        "\n\n"

        "OUTPUT: one finished vertical 9:16 sports banner. "
        "Preserve the upper branding/logo area from the master template. "
        "Do not add an invented logo."
    )

    payload={
        "aspect_ratio":
            "9:16",

        "image":
            referencias,

        "outputFormat":
            "png",

        "outputType":
            "binary",

        "prompt":
            prompt,
    }

    req=urllib.request.Request(
        url,
        data=json.dumps(
            payload,
            ensure_ascii=False
        ).encode(
            "utf-8"
        ),
        headers={
            "Content-Type":
                "application/json",

            "x-rapidapi-host":
                host,

            "x-rapidapi-key":
                key,
        },
        method="POST"
    )

    ultimo_erro=None

    for tentativa in range(
        1,
        3
    ):

        try:

            print("[RAPID_DEBUG] enviando requisicao IA", flush=True)

            with urllib.request.urlopen(
                req,
                timeout=240
            ) as resposta:

                body=resposta.read(
                    30*1024*1024
                )

                print(
                    "[RAPID_DEBUG] status=",
                    getattr(resposta,"status",200),
                    "bytes=",
                    len(body),
                    "type=",
                    resposta.headers.get("Content-Type"),
                    flush=True
                )

                status=getattr(
                    resposta,
                    "status",
                    200
                )

            if status!=200:

                raise RuntimeError(
                    f"RapidAPI HTTP {status}"
                )

            if not body:

                raise RuntimeError(
                    "RapidAPI retornou resposta vazia."
                )

            with Image.open(
                io.BytesIO(
                    body
                )
            ) as img:

                img.convert(
                    "RGB"
                ).save(
                    destino,
                    "PNG",
                    optimize=True
                )

            _aplicar_logo_config(
                destino,
                config
            )

            return destino

        except urllib.error.HTTPError as exc:

            try:

                detalhe=exc.read(
                    1500
                ).decode(
                    "utf-8",
                    errors="replace"
                )

            except Exception:

                detalhe=""

            ultimo_erro=RuntimeError(
                "RapidAPI retornou HTTP "
                f"{exc.code}: "
                f"{detalhe[:300]}"
            )

            if exc.code not in (
                429,
                500,
                502,
                503,
                504,
            ):
                break

        except Exception as exc:

            print(
                "[RAPID_DEBUG_ERRO]",
                repr(exc),
                flush=True
            )

            ultimo_erro=exc

        if tentativa<2:

            time.sleep(
                2
            )

    raise RuntimeError(
        "Não foi possível gerar usando o modelo "
        f"selecionado: {ultimo_erro}"
    )




CAPAS_FUTEBOL_MAP=Path(
    "/opt/infoserversbot/conteudos/capas_futebol_mapeamento.json"
)


def _mapa_capa(capa_path):
    try:
        dados=json.loads(
            CAPAS_FUTEBOL_MAP.read_text(
                encoding="utf-8"
            )
        )
    except Exception as exc:
        raise RuntimeError(
            "Não foi possível ler o mapeamento das capas: "
            +str(exc)
        ) from exc

    nome=Path(capa_path).name

    for item in dados.get("models",[]):
        if Path(
            str(
                item.get(
                    "file",
                    ""
                )
            )
        ).name == nome:
            return item

    numero=re.search(
        r"(\d+)",
        Path(capa_path).stem
    )

    if numero:
        numero=int(
            numero.group(1)
        )

        for item in dados.get(
            "models",
            []
        ):
            try:
                if int(
                    item.get(
                        "id",
                        -1
                    )
                ) == numero:
                    return item
            except Exception:
                pass

    raise RuntimeError(
        "Capa sem mapeamento: "
        +nome
    )


def _preparar_logo_para_caixa(
    logo,
    caixa
):
    x,y,w,h=[
        int(v)
        for v in caixa
    ]

    # ATUALIZE - LOGO CAPA MAIOR V2
    # Aumenta a área útil da logo em 25%,
    # preservando exatamente o mesmo centro.
    fator=1.25

    novo_w=int(
        w*fator
    )

    novo_h=int(
        h*fator
    )

    centro_x=x+w//2
    centro_y=y+h//2

    x=centro_x-novo_w//2
    y=centro_y-novo_h//2
    w=novo_w
    h=novo_h

    # Mantém a caixa dentro da arte 941x1672.
    if x < 0:
        x=0

    if y < 0:
        y=0

    if x+w > 941:
        x=941-w

    if y+h > 1672:
        y=1672-h

    logo=logo.convert(
        "RGBA"
    )

    alpha=logo.getchannel(
        "A"
    )

    bbox=alpha.getbbox()

    if bbox:
        logo=logo.crop(
            bbox
        )

    if (
        logo.width<=0
        or
        logo.height<=0
    ):
        return None,None

    escala=min(
        w/logo.width,
        h/logo.height
    )

    tamanho=(
        max(
            1,
            int(
                logo.width*escala
            )
        ),
        max(
            1,
            int(
                logo.height*escala
            )
        ),
    )

    logo=logo.resize(
        tamanho,
        Image.Resampling.LANCZOS
    )

    px=x+(
        w-logo.width
    )//2

    py=y+(
        h-logo.height
    )//2

    return logo,(px,py)


def _fonte_data_para_caixa(
    draw,
    texto,
    largura,
    altura
):
    fontes=[
        FONT_DIR/"Inter-Bold.ttf",
        FONT_DIR/"Inter-SemiBold.ttf",
        Path(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        ),
    ]

    for tamanho in range(
        min(
            46,
            max(
                26,
                int(
                    altura*0.80
                )
            )
        ),
        19,
        -1
    ):
        fonte=None

        for caminho in fontes:
            try:
                if caminho.is_file():
                    fonte=ImageFont.truetype(
                        str(caminho),
                        tamanho
                    )
                    break
            except Exception:
                pass

        if fonte is None:
            try:
                fonte=ImageFont.load_default()
            except Exception:
                continue

        box=draw.textbbox(
            (0,0),
            texto,
            font=fonte,
            stroke_width=3
        )

        tw=box[2]-box[0]
        th=box[3]-box[1]

        if (
            tw<=largura-8
            and
            th<=altura-6
        ):
            return fonte

    return ImageFont.load_default()


def gerar_capa_do_dia(
    config,
    day,
    destino
):
    """
    Capa de abertura determinística.
    Usa exatamente o PNG escolhido.
    Não usa IA.
    Acrescenta somente logo do cliente e data.
    """

    capa=Path(
        str(
            config.get(
                "_capa_path",
                ""
            )
        )
    )

    if not capa.is_file():
        return False

    # WEBSTREAM CAPAS AUTOMATICAS V1
    from cover_webstream import gerar_capa_automatica

    try:
        if gerar_capa_automatica(
            config,
            day,
            destino,
            _aplicar_logo_config
        ):
            print(
                "[WEBSTREAM_CAPA] geracao automatica OK",
                flush=True
            )
            return True
    except Exception as exc:
        print(
            "[WEBSTREAM_CAPA] falha automatica; "
            "utilizando gerador local: "
            + str(exc)[:300],
            flush=True
        )

    mapa=_mapa_capa(
        capa
    )

    with Image.open(
        capa
    ) as original:
        base=original.convert(
            "RGBA"
        )

    if base.size != (
        941,
        1672
    ):
        raise RuntimeError(
            "Tamanho inesperado da capa "
            +capa.name
            +": "
            +str(base.size)
        )

    logo_box=mapa.get(
        "logo_box"
    )

    if (
        isinstance(
            logo_box,
            list
        )
        and
        len(
            logo_box
        )==4
    ):
        logo=logo_image(
            config.get(
                "logo",
                ""
            )
        )

        if logo is not None:
            logo,pos=(
                _preparar_logo_para_caixa(
                    logo,
                    logo_box
                )
            )

            if (
                logo is not None
                and
                pos is not None
            ):
                base.alpha_composite(
                    logo,
                    pos
                )

    data_box=mapa.get(
        "date_box"
    )

    if not (
        isinstance(
            data_box,
            list
        )
        and
        len(
            data_box
        )==4
    ):
        raise RuntimeError(
            "Data sem posição definida em "
            +capa.name
        )

    dx,dy,dw,dh=[
        int(v)
        for v in data_box
    ]

    partes=str(
        day
    ).split(
        "-"
    )

    if (
        len(partes)==3
        and
        all(
            partes
        )
    ):
        data_texto=(
            partes[2]
            +"/"
            +partes[1]
            +"/"
            +partes[0]
        )
    else:
        data_texto=str(
            day
        )

    draw=ImageDraw.Draw(
        base
    )

    fonte=_fonte_data_para_caixa(
        draw,
        data_texto,
        dw,
        dh
    )

    bbox=draw.textbbox(
        (0,0),
        data_texto,
        font=fonte,
        stroke_width=3
    )

    tw=bbox[2]-bbox[0]
    th=bbox[3]-bbox[1]

    tx=dx+(
        dw-tw
    )//2-bbox[0]

    ty=dy+(
        dh-th
    )//2-bbox[1]

    # Somente o texto da data.
    # Sem caixa, moldura ou alteração do fundo.
    draw.text(
        (
            tx,
            ty
        ),
        data_texto,
        font=fonte,
        fill=(
            255,
            255,
            255,
            255
        ),
        stroke_width=3,
        stroke_fill=(
            0,
            0,
            0,
            210
        )
    )

    destino=Path(
        destino
    )

    destino.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    base.convert(
        "RGB"
    ).save(
        destino,
        "PNG",
        optimize=True
    )

    print(
        "[MEDIA_RENDER] capa_local_ok="
        +destino.name
        +" modelo="
        +capa.name
        +" data="
        +data_texto,
        flush=True
    )

    return True

def render(games,config,day,out,cache,progress=lambda n:None):
    if not games: raise ValueError('Não há jogos das ligas selecionadas nesta data.')
    if len(games)>160: raise ValueError('Selecione no máximo 160 jogos por geração.')
    out.mkdir(parents=True,exist_ok=True)
    # ATUALIZE RIVALIDADE MIX5 V2
    layout=config.get(
        'layout',
        'rivalidade'
    )

    # Compatibilidade com configurações antigas.
    if layout == 'individual':
        layout='rivalidade'

    if layout == 'agenda':
        layout='mix5'

    if layout == 'rivalidade':
        # 1 jogo por banner.
        n=1

    elif layout == 'mix5':
        # Até 5 jogos por banner.
        n=5

    else:
        raise ValueError(
            'Tipo de banner inválido.'
        )

    groups=[
        games[i:i+n]
        for i in range(
            0,
            len(games),
            n
        )
    ]

    badges={}
    if config.get('team_logos',True):
        for tid in {g.get(k) for g in games for k in ['home_id','away_id']}:
            if tid: badges[tid]=team_badge(tid,cache)
    files=[]

    # ATUALIZE CAPA IA V2
    # A capa é gerada separadamente e nunca recebe jogos individuais.
    capa_path=Path(str(config.get('_capa_path','')))

    if capa_path.is_file():
        capa_saida=out/'capa-001.png'

        if gerar_capa_do_dia(
            config,
            day,
            capa_saida
        ):
            files.append(capa_saida.name)

    # ATUALIZE IA PARALELA V1
    # Mantém exatamente a mesma geração, mas permite até
    # 3 banners simultâneos para reduzir o tempo total.
    if not config.get('_modelo_path'):

        raise RuntimeError(
            'O modelo selecionado não chegou ao renderizador. '
            'A geração foi interrompida para evitar criar '
            'um banner diferente do escolhido.'
        )

    from concurrent.futures import ThreadPoolExecutor, as_completed

    def gerar_banner(item):

        i,group=item
        destino=out/f'banner-{i:03d}.png'

        print(
            '[MEDIA_RENDER] paralelo '
            f'banner={i} '
            f'modelo={config.get("_modelo_nome")} '
            f'categoria={config.get("_modelo_categoria")} '
            f'layout={config.get("layout")} '
            f'jogos={len(group)}',
            flush=True
        )

        gerar_com_modelo_escolhido(
            group,
            config,
            day,
            destino
        )

        return i,destino.name

    resultados={}

    with ThreadPoolExecutor(max_workers=4) as executor:

        futuros=[
            executor.submit(
                gerar_banner,
                (i,group)
            )
            for i,group in enumerate(groups,1)
        ]

        concluidos=0

        for futuro in as_completed(futuros):

            i,nome=futuro.result()
            resultados[i]=nome

            concluidos+=1
            progress(concluidos)

    # Preserva a ordem banner-001, banner-002...
    for i in sorted(resultados):
        files.append(resultados[i])
    output_mode=config.get(
        'output_mode',
        'both'
    )

    # output_mode é a fonte única da verdade.
    # "banner" nunca cria MP4.
    if output_mode in ('both','video'):
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe(); W,H=FORMATS[config['format']]; seconds=config['seconds_per_page']
        for part,start in enumerate(range(0,len(groups),12),1):
            segments=[]
            for idx in range(start,min(start+12,len(groups))):
                segment=out/f'segment-{idx:03d}.mp4'; segments.append(segment); frames=seconds*25
                filt=f"zoompan=z='min(zoom+0.00015,1.012)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps=25,fade=t=in:st=0:d=0.3,fade=t=out:st={seconds-0.3}:d=0.3,format=yuv420p"
                subprocess.run([exe,'-y','-loglevel','error','-threads','2','-filter_threads','1','-i',str(out/f'banner-{idx+1:03d}.png'),'-vf',filt,'-frames:v',str(frames),'-c:v','libx264','-preset','veryfast','-crf','24','-threads','2','-an',str(segment)],check=True,timeout=180,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                progress(len(groups)+idx+1)
            concat=out/'concat.txt'; concat.write_text(''.join("file '"+p.name+"'\n" for p in segments))
            video=out/f'video-{part:02d}.mp4'
            subprocess.run([exe,'-y','-loglevel','error','-f','concat','-safe','1','-i',str(concat),'-c','copy','-movflags','+faststart',str(video)],check=True,timeout=40,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

            # ATUALIZE OUTPUT MODE AUDIO V1
            audio_path=Path(
                str(
                    config.get(
                        '_audio_path',
                        ''
                    )
                )
            )

            if (
                config.get(
                    'audio_mode'
                )
                in (
                    'own',
                    'library',
                )
                and
                audio_path.is_file()
            ):
                com_audio=out/f'video-{part:02d}-audio.mp4'

                subprocess.run(
                    [
                        exe,
                        '-y',
                        '-loglevel','error',

                        '-i',
                        str(video),

                        '-stream_loop','-1',
                        '-i',
                        str(audio_path),

                        '-map','0:v:0',
                        '-map','1:a:0',

                        '-c:v','copy',
                        '-c:a','aac',
                        '-b:a','160k',

                        '-shortest',
                        '-movflags','+faststart',

                        str(com_audio),
                    ],
                    check=True,
                    timeout=120,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )

                com_audio.replace(
                    video
                )

            files.append(video.name); concat.unlink()
            for p in segments: p.unlink()
    # Se cliente pediu somente vídeo,
    # os PNG foram necessários como frames,
    # mas não são entregues no resultado final.
    if output_mode == 'video':

        para_remover=[
            nome
            for nome in files
            if nome.endswith('.png')
        ]

        for nome in para_remover:

            try:
                (
                    out
                    / nome
                ).unlink(
                    missing_ok=True
                )
            except Exception:
                pass

        files=[
            nome
            for nome in files
            if not nome.endswith('.png')
        ]

    # Se pediu somente banner,
    # não haverá MP4.
    if output_mode == 'banner':

        files=[
            nome
            for nome in files
            if not nome.endswith('.mp4')
        ]

    return files
