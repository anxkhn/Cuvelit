import time
from threading import Lock

from flask import Flask, render_template, jsonify
import requests

app = Flask(__name__)

API_URL = "https://api.cuvette.tech/api/v1/externaljobs"
CACHE_SECONDS = 300
RETRY_SECONDS = 30
cache = {"jobs": None, "expires": 0}
cache_lock = Lock()


def with_safe_link(job):
    link = str(job.get('redirectLink') or '')
    is_web_link = link.lower().startswith(('http://', 'https://'))
    return {**job, 'redirectLink': link if is_web_link else None}


def get_jobs():
    # The lock lets one request at a time call the API. A failure is cached too,
    # so that waiting requests do not each wait for the timeout.
    with cache_lock:
        if time.monotonic() >= cache["expires"]:
            try:
                response = requests.get(API_URL, timeout=5)
                response.raise_for_status()
                cache["jobs"] = [with_safe_link(job) for job in response.json()['data']]
                cache["expires"] = time.monotonic() + CACHE_SECONDS
            except (requests.RequestException, AttributeError, KeyError, TypeError, ValueError):
                app.logger.exception("Could not load jobs")
                cache["expires"] = time.monotonic() + RETRY_SECONDS
        return cache["jobs"]


@app.route('/')
def index():
    jobs = get_jobs()
    if jobs is None:
        return "Could not load jobs. Try again later.", 502
    return render_template('index.html', data=jobs)
if __name__ == '__main__':
    app.run()
