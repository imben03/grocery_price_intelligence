import logging


def configure_logging(level: int = logging.INFO) -> None:
    """One log format for scripts and notebooks.

    ``force=True`` matters in Jupyter, where a handler may already be attached.
    """
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        force=True,
    )
