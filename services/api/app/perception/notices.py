from app.schemas import ReportWarning, WarningCode

MESSAGES: dict[WarningCode, str] = {
    "scanned_pdf": "Teks di PDF ini tidak bisa dibaca. Tempelkan isi CV sebagai teks.",
    "few_skills_found": "Hanya sedikit keahlian yang terbaca dari PDF ini. "
    "Coba tempelkan isi CV sebagai teks.",
    "low_ocr_confidence": "Sebagian syarat di gambar lowongan sulit dibaca, "
    "jadi syarat itu ditandai belum pasti.",
    "experience_unclear": "Lama pengalaman kerja tidak terbaca dari CV. "
    "Kamu bisa mengaturnya sendiri.",
}


def report_warning(code: WarningCode) -> ReportWarning:
    return ReportWarning(code=code, message=MESSAGES[code])
