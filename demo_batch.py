from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys,subprocess,time,json
def run(n):
    time.sleep((n-101)*3)
    with open('fs%d.log'%n,'a') as log:
        return subprocess.run([sys.executable,'-u','-B','demo_worker.py',str(n),'--send'],stdout=log,stderr=log).returncode
if __name__=='__main__':
    assert sys.argv[1:]==['--send']
    for i in range(120):
        if 'address' in json.loads(Path('demo-network.json').read_text()):break
        time.sleep(5)
    else:raise RuntimeError('Deployment not finalized')
    with ThreadPoolExecutor(6) as pool:
        results=list(pool.map(run,range(101,107)))
        print(results)
        sys.exit(any(results))
