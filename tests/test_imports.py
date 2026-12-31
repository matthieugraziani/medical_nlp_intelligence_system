"""Smoke tests for application package imports."""


def test_application_entrypoint_imports() -> None:
    import main

    assert callable(main.run_full_watch)


def test_package_exports_import() -> None:
    from src.agents import (
        marketwatch_agent,
        publicwatch_agent,
        regulatory_agent,
        techwatch_agent,
    )
    from src.notifications import send_email, send_slack
    from src.reporting import generate_unified_pdf

    assert all(
        callable(item)
        for item in (
            marketwatch_agent,
            publicwatch_agent,
            regulatory_agent,
            techwatch_agent,
            send_email,
            send_slack,
            generate_unified_pdf,
        )
    )
