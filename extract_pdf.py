import PyPDF2

pdf_path = r"c:\Users\Ajeet\Desktop\Velozity Global Solutions - Backend Developer - Technical Hiring Assessment.pdf"

with open(pdf_path, 'rb') as file:
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"

print(text)