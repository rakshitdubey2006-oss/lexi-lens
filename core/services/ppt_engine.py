from pptx import Presentation


def extract_text_from_pptx(file_path):
    """
    Parses a .pptx file and extracts text from all slides.
    """
    try:
        prs = Presentation(file_path)
        text_runs = []

        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    # Get clean text
                    text = shape.text.strip()
                    if text:
                        text_runs.append(text)

        return " ".join(text_runs)
    except Exception as e:
        print(f"PPTX Error: {e}")
        return "Error reading PowerPoint file."