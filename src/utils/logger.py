import logging
import sys

def get_logger(name: str):
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s | %(levelname)-7s | %(name)s | %(message)s')
        
        stdout_handler = logging.StreamHandler(sys.stdout)
        stdout_handler.setFormatter(formatter)
        logger.addHandler(stdout_handler)
    return logger

log = get_logger("ETL")

def log_result(check_name: str, passed: bool, error: str = "", warn: bool = False):
    if passed:
        log.info(f"[PASS] {check_name}")
    elif warn:
        log.warning(f"[WARN] {check_name} -> {error}")
    else:
        log.error(f"[FAIL] {check_name} -> {error}")
