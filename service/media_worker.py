"""Um processo de renderização por instalação, independente do worker de cobrança."""
import fcntl,time
from app import DATA,media_tick
lock=open(DATA/'media-worker.lock','w')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Outro worker de mídia já está ativo.')
while True:
 try:media_tick()
 except Exception as e:print('Rotina de mídia:',type(e).__name__,flush=True)
 time.sleep(15)
