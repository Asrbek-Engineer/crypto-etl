import time
from extract import run_extract
from load import run_load
from logger import get_logger

logger = get_logger("pipeline")

def run_pipeline():
    logger.info("Pipeline started")
    pipeline_start = time.perf_counter()
    try:
        # Extract
        start = time.perf_counter()
        run_extract()
        elapsed = time.perf_counter() - start
        logger.info(f"Extract step done in {elapsed:.2f} s")

        # Load
        start = time.perf_counter()
        run_load()
        elapsed = time.perf_counter() - start
        logger.info(f"Load step done in {elapsed:.2f} s")

        pipeline_elapsed = time.perf_counter() - pipeline_start
        logger.info(f"Pipeline finished in {pipeline_elapsed:.2f} s")
    except Exception:
        logger.exception("Pipeline failed")
        raise


if __name__ == "__main__":
    run_pipeline()
