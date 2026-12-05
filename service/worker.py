import time
from app import tick
while True:
 try:tick()
 except Exception as e:print('Falha na rotina:',type(e).__name__,flush=True)
 time.sleep(60)
