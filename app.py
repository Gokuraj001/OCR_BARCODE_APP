from fileinput import filename

from flask import (
    Flask,
    render_template,
    request,
    send_from_directory
)

import os
from pdf2image import convert_from_path
import pytesseract
from PIL import Image
from werkzeug.utils import secure_filename
from barcode import Code39
from barcode.writer import ImageWriter


app = Flask(__name__)

# =========================
# CONFIGURATION
# =========================

UPLOAD_FOLDER = "uploads"
GENERATED_FOLDER = "generated"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["GENERATED_FOLDER"] = GENERATED_FOLDER

# Tesseract Path
# pytesseract.pytesseract.tesseract_cmd = (
#     r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# )

# Poppler Path
# POPPLER_PATH = r"C:\poppler-25.12.0\Library\bin"

# Create folders if missing
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GENERATED_FOLDER, exist_ok=True)


# =========================
# HOME PAGE
# =========================

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg",
    "pdf"
}

def allowed_file(filename):
    return (
        "." in filename and
        filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )





@app.route("/")
def home():
    return render_template("index.html")


# =========================
# OCR ROUTE
# =========================

@app.route("/ocr", methods=["POST"])
def ocr():

    uploaded_file = request.files.get("image")

    if not uploaded_file:
        return render_template(
            "index.html",
            extracted_text="No file uploaded."
        )

    if uploaded_file.filename == "":
        if not allowed_file(
            uploaded_file.filename
        ):
            return render_template(
                "index.html",
                extracted_text=(
                    "Only PDF, PNG, JPG and JPEG files are allowed."
                )
            )
        # return render_template(
        #     "index.html",
        #     extracted_text="No file selected."
        # )

    filename = secure_filename(
    uploaded_file.filename
    )

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    uploaded_file.save(file_path)

    extracted_text = ""

    try:

        # PDF OCR
        if uploaded_file.filename.lower().endswith(".pdf"):

            pages = convert_from_path(
                file_path
                # poppler_path=POPPLER_PATH
            )

            for page in pages:
                extracted_text += pytesseract.image_to_string(page)
                extracted_text += "\n"

        # Image OCR
        else:

            image = Image.open(file_path)

            extracted_text = pytesseract.image_to_string(
                image
            )

    except Exception as e:

        return render_template(
            "index.html",
            extracted_text=f"Error: {str(e)}"
        )

    # Clean OCR Text
    cleaned_lines = []

    for line in extracted_text.splitlines():

        line = line.strip()

        if line:
            cleaned_lines.append(line)

    barcode_data = "\n".join(cleaned_lines)

    return render_template(
        "index.html",
        extracted_text=extracted_text,
        barcode_data=barcode_data
    )


# =========================
# BARCODE GENERATION
# =========================

@app.route("/generate_barcodes", methods=["POST"])
def generate_barcodes():

    barcode_text = request.form.get(
        "barcode_data",
        ""
    )

    codes = barcode_text.splitlines()

    generated_files = []

    for code in codes:

        code = code.strip()
        code = code.replace(" ", "")

        if not code:
            continue

        try:

            barcode_obj = Code39(
                code,
                writer=ImageWriter(),
                add_checksum=False
            )

            save_path = os.path.join(
                GENERATED_FOLDER,
                code
            )

            barcode_obj.save(save_path)

            generated_files.append(
                f"{code}.png"
            )

        except Exception as e:

            print(
                f"Error generating barcode for {code}: {e}"
            )

    return render_template(
        "index.html",
        barcode_files=generated_files,
        barcode_data=barcode_text
    )


# =========================
# SERVE GENERATED IMAGES
# =========================

@app.route("/generated/<filename>")
def generated_file(filename):

    return send_from_directory(
        GENERATED_FOLDER,
        filename
    )


# =========================
# START APPLICATION
# =========================

if __name__ == "__main__":
    app.run(debug=True)