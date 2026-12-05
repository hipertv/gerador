"""Consulta isolada: arquivos originais do gerador de capas (sem executar no processo da API)."""
import json,sys,contextlib,io
from pathlib import Path
if __name__ == '__main__':
    day=sys.argv[1]; entries=json.load(sys.stdin)
    root=Path(__file__).resolve().parent.parent/'integracao'
    sys.path.insert(0,str(root))
    # módulos originais importam futebol.canais_tv; pacote criado no deploy
    with contextlib.redirect_stdout(io.StringIO()):
        from futebol.canais_tv_multifonte import adicionar_canais
        got=adicionar_canais(entries,day)
    print(json.dumps(got,ensure_ascii=False))
