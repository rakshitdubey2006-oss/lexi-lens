from django.shortcuts import render
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.http import JsonResponse, HttpResponse
import os
import uuid
import json
import zipfile
import io

# ReportLab imports for PDF generation
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# Import services
from .services.ocr_engine import extract_text
from .services.tts_engine import generate_audio_file
from .services.ppt_engine import extract_text_from_pptx
from .services.pdf_engine import extract_text_from_pdf

# Consolidated imports from LLM Engine
from .services.llm_engine import (
    simplify_text,
    apply_bionic,
    apply_syllabification,
    generate_quiz_json,
    get_definition,
    chat_with_context,
    generate_summary_points,
    generate_mindmap_code,
    rewrite_with_persona,
    generate_flashcards
)


def index(request):
    return render(request, 'core/index.html')


def process_image(request):
    if request.method == 'POST' and request.FILES.get('image'):
        uploaded_file = request.FILES['image']
        fs = FileSystemStorage()
        filename = fs.save(uploaded_file.name, uploaded_file)
        file_path = fs.path(filename)
        file_url = fs.url(filename)

        # CHECK FILE TYPE
        file_ext = os.path.splitext(filename)[1].lower()

        display_image_url = None
        is_ppt = False
        is_pdf = False

        if file_ext == '.pptx':
            # PowerPoint Logic
            raw_text = extract_text_from_pptx(file_path)
            is_ppt = True
        elif file_ext == '.pdf':
            # PDF Logic
            raw_text = extract_text_from_pdf(file_path)
            is_pdf = True
        else:
            # Image Logic (OCR)
            raw_text = extract_text(file_path)
            display_image_url = file_url

        # AI Pipeline
        simplified_text = simplify_text(raw_text)
        summary_html = generate_summary_points(simplified_text)
        bionic_html = apply_bionic(simplified_text)
        syllable_html = apply_syllabification(simplified_text)

        # Audio Generation
        audio_filename = f"speech_{uuid.uuid4()}.mp3"
        audio_path_sys = os.path.join(settings.MEDIA_ROOT, 'audio', audio_filename)
        os.makedirs(os.path.dirname(audio_path_sys), exist_ok=True)
        generate_audio_file(simplified_text, audio_path_sys)

        context = {
            'original': raw_text,
            'simplified_text': simplified_text,  # Used for export
            'bionic_content': bionic_html,
            'syllable_content': syllable_html,
            'audio_url': f"{settings.MEDIA_URL}audio/{audio_filename}",
            'audio_filename': audio_filename,
            'image_url': display_image_url,
            'summary_points': summary_html,
            'is_ppt': is_ppt,
            'is_pdf': is_pdf,
            'ppt_name': filename
        }
        return render(request, 'core/result.html', context)

    return render(request, 'core/index.html')


# --- DOWNLOAD STUDY PACK VIEW ---
def download_study_pack(request):
    if request.method == "POST":
        # 1. Get Data
        text_content = request.POST.get('text_content', '')
        summary_html = request.POST.get('summary', '')
        audio_filename = request.POST.get('audio_filename', '')

        # 2. Create In-Memory ZIP
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as zip_file:

            # A. Add Audio File
            audio_path = os.path.join(settings.MEDIA_ROOT, 'audio', audio_filename)
            if os.path.exists(audio_path):
                zip_file.write(audio_path, arcname="Lexi_Audio.mp3")

            # B. Generate PDF Notes
            pdf_buffer = io.BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
            styles = getSampleStyleSheet()
            story = []

            story.append(Paragraph("Lexi-Lens Study Pack", styles['Title']))
            story.append(Spacer(1, 12))
            story.append(Paragraph("<b>Summary:</b>", styles['Heading2']))
            # Simple HTML cleanup for PDF
            clean_summary = summary_html.replace("<ul>", "").replace("</ul>", "").replace("<li>", "• ").replace("</li>",
                                                                                                                "<br/>")
            story.append(Paragraph(clean_summary, styles['BodyText']))
            story.append(Spacer(1, 12))
            story.append(Paragraph("<b>Simplified Text:</b>", styles['Heading2']))
            story.append(Paragraph(text_content, styles['BodyText']))

            doc.build(story)
            zip_file.writestr("Study_Notes.pdf", pdf_buffer.getvalue())

            # C. Add Flashcards CSV
            try:
                flashcards_json = generate_flashcards(text_content)
                cards = json.loads(flashcards_json)
                # Handle different JSON structures AI might return
                if isinstance(cards, dict) and 'flashcards' in cards:
                    cards = cards['flashcards']

                csv_content = "Front,Back\n"
                for card in cards:
                    csv_content += f"{card.get('front', '')},{card.get('back', '')}\n"
                zip_file.writestr("Flashcards_Anki.csv", csv_content)
            except Exception as e:
                print(f"CSV Error: {e}")

        # 3. Return ZIP
        buffer.seek(0)
        response = HttpResponse(buffer, content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename="Lexi_Study_Pack.zip"'
        return response

    return HttpResponse("Error")


# --- API ENDPOINTS FOR AJAX (THESE WERE MISSING) ---

def api_generate_quiz(request):
    if request.method == "POST":
        text = request.POST.get('context', '')
        quiz_data = generate_quiz_json(text)
        return JsonResponse({'quiz': quiz_data})
    return JsonResponse({'error': 'Invalid request'}, status=400)


def api_define_word(request):
    if request.method == "POST":
        word = request.POST.get('word', '')
        context = request.POST.get('context', '')
        definition = get_definition(word, context)
        return JsonResponse({'definition': definition})
    return JsonResponse({'error': 'Invalid request'}, status=400)


def api_chat(request):
    if request.method == "POST":
        question = request.POST.get('question', '')
        context = request.POST.get('context', '')
        answer = chat_with_context(context, question)
        return JsonResponse({'answer': answer})
    return JsonResponse({'error': 'Invalid request'}, status=400)


def api_mindmap(request):
    if request.method == "POST":
        text = request.POST.get('context', '')
        code = generate_mindmap_code(text)
        return JsonResponse({'code': code})
    return JsonResponse({'error': 'Invalid request'}, status=400)


def api_rewrite(request):
    if request.method == "POST":
        text = request.POST.get('context', '')
        persona = request.POST.get('persona', 'normal')

        new_text = rewrite_with_persona(text, persona)
        bionic_html = apply_bionic(new_text)

        return JsonResponse({
            'new_text': new_text,
            'bionic_html': bionic_html
        })
    return JsonResponse({'error': 'Invalid request'}, status=400)