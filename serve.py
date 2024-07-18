import multiprocessing
import os
import signal
import subprocess
import sys

cpu_count = multiprocessing.cpu_count()
model_server_workers = cpu_count


def sigterm_handler(nginx_pid, gunicorn_http1_pid, gunicorn_http2_pid):
    try:
        os.kill(nginx_pid, signal.SIGQUIT)
    except OSError:
        pass
    try:
        os.kill(gunicorn_http1_pid, signal.SIGTERM)
    except OSError:
        pass
    try:
        os.kill(gunicorn_http2_pid, signal.SIGTERM)
    except OSError:
        pass
    sys.exit(0)
    
    
def start_server():
    print(f'Starting GenAI Gateway Service with {model_server_workers} workers')
    print(f"Current dir is {os.getcwd()}. Let try running gunicorn locally ")

    subprocess.check_call(['ln','-sf','/dev/stdout','/var/log/nginx/access.log'])    
    subprocess.check_call(['ln','-sf','/dev/stderr','/var/log/nginx/error.log'])
    
    nginx = subprocess.Popen(['nginx','-c','/opt/app/nginx.conf'])
    gunicorn_http1 = subprocess.Popen(['gunicorn', 
                                 '-k','uvicorn.workers.UvicornWorker',
                                 '-w',str(2 * int(model_server_workers) + 1),
                                 '-b', '127.0.0.1:8000',
                                 'asgi:apphttps1'])
    gunicorn_http2 = subprocess.Popen(['gunicorn', 
                                 '-k','uvicorn.workers.UvicornWorker',
                                 '-w',str(2 * int(model_server_workers) + 1),
                                 '-b', '127.0.0.1:8050',
                                 'asgi:apphttps2'])
    signal.signal(signal.SIGTERM, lambda a, b: sigterm_handler(nginx.pid, gunicorn_http1.pid, gunicorn_http2.pid))

    
    pids = {nginx.pid, gunicorn_http1.pid, gunicorn_http2.pid}
    while True:
        pid, _ = os.wait()
        if pid in pids:
            break
    sigterm_handler(nginx.pid, gunicorn_http1.pid, gunicorn_http2.pid)
    print('Server exiting')
    
if __name__ == '__main__':
    start_server()  
