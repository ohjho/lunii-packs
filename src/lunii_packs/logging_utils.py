import logging

from tqdm import tqdm

from lunii_packs.api.constants import LUNII_LOGGER


class LuniiPacksLoggingHandler(logging.StreamHandler):
    def emit(self, record):
        try:
            msg = self.format(record)
            tqdm.write(msg)
        except Exception:
            self.handleError(record)


def initialize_logger(log_level):
    logger = logging.getLogger(LUNII_LOGGER)
    logger.addHandler(LuniiPacksLoggingHandler())
    logger.setLevel(log_level)
