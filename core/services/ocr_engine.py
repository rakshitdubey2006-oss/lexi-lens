import easyocr

# Initialize reader (English) - Set gpu=True if you have NVIDIA, else False
reader = easyocr.Reader(['en'], gpu=False)

def extract_text(image_path):
    try:
        # detail=0 returns just the text list
        result = reader.readtext(image_path, detail=0)
        return " ".join(result)
    except Exception as e:
        print(f"OCR Error: {e}")
        return "Error reading text."