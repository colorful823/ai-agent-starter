"""Small helper script to inspect installed LangChain version."""

import logging

import langchain


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    logger = logging.getLogger(__name__)
    logger.info("langchain version: %s", langchain.__version__)


if __name__ == "__main__":
    main()


