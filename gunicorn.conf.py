"""One process with several threads fits the 512 MB of Render's free plan."""
import os

bind = f"0.0.0.0:{os.getenv('PORT', '10000')}"  # Render tells us the port through PORT
workers = int(os.getenv("WEB_CONCURRENCY", "1"))
threads = 8
worker_class = "gthread"
timeout = 180           # slow uploads over a weak connection
graceful_timeout = 25
keepalive = 65
worker_tmp_dir = "/dev/shm"
accesslog = "-"
access_log_format = '%(m)s %(U)s %(s)s %(b)sB %(L)ss'  # no IPs, cookies or query strings
errorlog = "-"
control_socket_disable = True  # an admin socket we do not use
