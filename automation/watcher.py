import sys
import os
import time
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from config import WATCHED_DIR, LOG_LEVEL
from automation.ingestor import ingest_file

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s  [%(levelname)s]  %(message)s",
)
logger = logging.getLogger("watcher")


class NewFileHandler(FileSystemEventHandler):

    def on_created(self, event):
        if event.is_directory:
            return

        filepath = event.src_path
        logger.info("New file detected: %s", filepath)

        time.sleep(0.5)

        result = ingest_file(filepath)
        if result["success"]:
            logger.info("Ingested: %s", result["message"])
        else:
            logger.warning("Skipped: %s", result["message"])


def start_watching():
    os.makedirs(WATCHED_DIR, exist_ok=True)
    logger.info("Watching directory: %s", WATCHED_DIR)

    observer = Observer()
    observer.schedule(NewFileHandler(), WATCHED_DIR, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping watcher...")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    start_watching()
