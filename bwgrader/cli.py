import logging

import bwgrader.batch.batch as batch
import bwgrader.check.check as check
import bwgrader.review.review as review

from bwgrader.argument_parser.argument_parser import ArgumentParser
from bwgrader.batch.batch_parameters import BatchParameters
from bwgrader.check.check_parameters import CheckParameters
from bwgrader.review.review_parameters import ReviewParameters


def main():
    logging.basicConfig(
        format="%(asctime)s  [%(levelname)s]  %(message)s",
        level=logging.INFO,
        datefmt="%Y-%m-%d %I:%M:%S %p",
    )

    parser = ArgumentParser.create_parser()
    args = parser.parse_args()

    if args.command == "check":
        check.run(CheckParameters.from_args(args))
    elif args.command == "review":
        review.run(ReviewParameters.from_args(args))
    elif args.command == "batch":
        batch.run(BatchParameters.from_args(args))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
