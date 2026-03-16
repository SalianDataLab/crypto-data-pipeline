from __future__ import annotations

def run_extract() -> None:
    from extract import main as extract_main

    extract_main()


def run_transform() -> None:
    from transform import main as transform_main

    transform_main()


def run_load() -> None:
    from load import main as load_main

    load_main()


def run_full_pipeline() -> None:
    run_extract()
    run_transform()
    run_load()
