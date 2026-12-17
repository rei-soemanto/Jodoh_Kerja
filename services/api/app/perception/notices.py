from app.perception.config import load_settings
from app.schemas import ReportWarning, WarningCode


def message(code: WarningCode) -> str:
    match code:
        case "scanned_pdf":
            return "The text in this PDF cannot be read. Paste your CV as text instead."
        case "few_skills_found":
            return (
                f"We found fewer than {load_settings().minimum_cv_skills} skills. "
                "Check that the PDF has text in it, not a scan, or paste your CV as text."
            )
        case "low_ocr_confidence":
            return (
                "Part of the job image was hard to read, "
                "so the requirements read there are marked as not certain."
            )
        case "unknown_requirement":
            return (
                "Some requirements are not in the Jodoh Kerja skill list yet, "
                "so they are shown as unknown."
            )
        case "experience_unclear":
            return (
                "Your years of experience could not be read from your CV. "
                "You can set them yourself."
            )
        case "path_not_optimal":
            return (
                "The search stopped early, so these learning suggestions "
                "may not have the fewest hours."
            )


def report_warning(code: WarningCode) -> ReportWarning:
    return ReportWarning(code=code, message=message(code))
