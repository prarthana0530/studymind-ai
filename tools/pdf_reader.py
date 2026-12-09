import pymupdf

def extract_pdf_text(uploaded_file):
    try:
        pdf_data = uploaded_file.read()

        document = pymupdf.open(
            stream=pdf_data,
            filetype="pdf"
        )

        extracted_text = []

        for page_number, page in enumerate(document):
            text = page.get_text()
            extracted_text.append(
                f"Page {page_number + 1}\n{text}"
            )

        document.close()

        return "\n\n".join(extracted_text)

    except Exception as error:
        raise ValueError(f"Unable to read PDF: {error}")