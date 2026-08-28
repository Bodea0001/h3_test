from logging_config import configure_logging
from presentation.app import create_app

configure_logging()
app = create_app()
