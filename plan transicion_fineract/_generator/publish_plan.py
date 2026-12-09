"""Regenera todos los artefactos del plan de transición."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import plan_docx  # noqa: E402
import plan_html  # noqa: E402
import validate_plan  # noqa: E402

plan_docx.main()
plan_html.main()
sys.exit(validate_plan.main())
