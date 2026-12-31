from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys
def deploy(name):
    code=Path('studio.py').read_text().replace('FlightShield.py',name+'Queue.py').replace('network.json',name+'Queue.json')
    return subprocess.run([sys.executable,'-u','-B','-c',code,'--send']).returncode
with ThreadPoolExecutor(2) as pool:print(list(pool.map(deploy,['FlightShieldDemo','FlightShield'])))
