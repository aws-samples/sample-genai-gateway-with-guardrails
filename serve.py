import multiprocessing
import os
import signal
import subprocess
import sys

cpu_count = multiprocessing.cpu_count()
model_server_workers = 60
def sigterm_handler(ngnix_pid, gunicorn_pid):
    try:
        os.kill(ngnix_pid, signal.SIGQUIT)
    except OSError:
        pass
    try:
        os.kill(gunicorn_pid, signal.SIGTERM)
    except OSError:
        pass
    sys.exit(0)
    
    
def start_server():
    subprocess.check_call(['ln','-sf','/dev/stdout','/var/log/ngnix/access.log'])    
    subprocess.check_call(['ln','-sf','/dev/stderr','/var/log/ngnix/error.log'])
    
    ngnix = subprocess.Popen(['ngnix','-c','/opt/app/nginx.conf'])
    gunicorn = subprocess.Popen(['gunicorn', 
                                 '-k','uvicorn.workers.UvicornWorker',
                                 '-w',str(2*int(model_server_workers) + 1),
                                 '-b', '0.0.0.0:8000',
                                 'asgi:apphttps1'])
    signal.signal(signal.SIGTERM, lambda a, b: sigterm_handler(ngnix.pid, gunicorn.pid))
    pids = {ngnix.pid, gunicorn.pid}
    while True:
        pid, _ = os.wait()
        if pid in pids:
            break
    sigterm_handler(ngnix.pid, gunicorn.pid)
    print('Server exiting')
    
    if __name__ == '__main__':
        start_server()  