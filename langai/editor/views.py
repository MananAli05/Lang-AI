from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
import json
import pymupdf

from .models import Document, EditHistory, PlagiarismResult
from .forms import DocumentForm, TextProcessForm
from .ai_engine import (
    check_grammar, translate_text, check_plagiarism,
    summarize_text, SUPPORTED_LANGUAGES
)
@login_required
def dashboard_view(request):
    user = request.user
    now  = timezone.now()

    # Stats
    total_docs   = Document.objects.filter(user=user).count()
    total_edits  = EditHistory.objects.filter(user=user).count()
    today_edits  = EditHistory.objects.filter(user=user, created_at__date=now.date()).count()
    week_edits   = EditHistory.objects.filter(user=user, created_at__gte=now - timedelta(days=7)).count()

    # Operation breakdown
    ops = EditHistory.objects.filter(user=user).values('operation').annotate(count=Count('id'))
    op_data = {o['operation']: o['count'] for o in ops}

    # Recent activity
    recent_history = EditHistory.objects.filter(user=user).select_related('document')[:8]
    recent_docs    = Document.objects.filter(user=user)[:5]

    context = {
        'total_docs':      total_docs,
        'total_edits':     total_edits,
        'today_edits':     today_edits,
        'week_edits':      week_edits,
        'op_data':         json.dumps(op_data),
        'recent_history':  recent_history,
        'recent_docs':     recent_docs,
    }
    return render(request, 'editor/dashboard.html', context)


@login_required
def editor_view(request):
    form = TextProcessForm()
    result = None
    active_op = None

    if request.method == 'POST':
        form = TextProcessForm(request.POST)

        if form.is_valid():
            text      = form.cleaned_data['text']
            operation = form.cleaned_data['operation']
            active_op = operation
            force_offline = request.POST.get('offline_mode') == 'on'

            if operation == 'grammar':
                result = check_grammar(text, force_offline=force_offline)
                op_label = 'grammar'

            elif operation == 'translate':
                target = form.cleaned_data['target_language']
                result = translate_text(text, target, force_offline=force_offline)
                op_label = 'translate'

            elif operation == 'plagiarism':
                docs = Document.objects.exclude(user=request.user)
                result = check_plagiarism(text, list(docs), force_offline=force_offline)
                if result.get('success'):
                    PlagiarismResult.objects.create(
                        user=request.user,
                        input_text=text,
                        similarity_score=result['similarity_score'],
                        is_plagiarized=result['is_plagiarized'],
                        details=result.get('details', []),
                    )
                op_label = 'plagiarism'

            elif operation == 'summarize':
                count = int(form.cleaned_data.get('sentences_count') or 3)
                result = summarize_text(text, count)
                op_label = 'summarize'

            else:
                result = {'success': False, 'error': 'Unknown operation'}
                op_label = 'unknown'
            if result and result.get('success', True) and 'error' not in result:
                output = (
                    result.get('corrected') or
                    result.get('translated') or
                    result.get('summary') or
                    f"Similarity: {result.get('similarity_score', 0)}%"
                )
                EditHistory.objects.create(
                    user=request.user,
                    operation=operation,
                    input_text=text,
                    output_text=output or '',
                    metadata={'model': result.get('model', ''), 'op': operation},
                )
        else:
            messages.error(request, "Please fix the form errors.")

    context = {
        'form':             form,
        'result':           result,
        'active_op':        active_op,
        'supported_langs':  SUPPORTED_LANGUAGES,
    }
    return render(request, 'editor/editor.html', context)


@login_required
def history_view(request):
    history = EditHistory.objects.filter(user=request.user).select_related('document')

    # Filter
    op_filter = request.GET.get('op', '')
    if op_filter:
        history = history.filter(operation=op_filter)

    context = {
        'history':    history,
        'op_filter':  op_filter,
        'operations': EditHistory.OPERATION_CHOICES,
    }
    return render(request, 'editor/history.html', context)


@login_required
def save_document(request):
    if request.method == 'POST':
        form = DocumentForm(request.POST)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.user = request.user
            doc.save()
            messages.success(request, f'Document "{doc.title}" saved successfully!')
            return redirect('dashboard')
        messages.error(request, "Please fix the errors.")
    else:
        form = DocumentForm()

    return render(request, 'editor/save_document.html', {'form': form})
import os
from django.http import HttpResponse

@login_required
def process_document(request):
    if request.method == 'POST':
        uploaded = request.FILES.get('document')
        operation = request.POST.get('operation', 'grammar')

        if not uploaded:
            messages.error(request, 'Please upload a file.')
            return redirect('process_document')

        # Read file content
        ext  = os.path.splitext(uploaded.name)[1].lower()
        text = ''

        try:
            if ext == '.txt':
                text = uploaded.read().decode('utf-8', errors='ignore')

            elif ext == '.pdf':
                import PyPDF2, io
                reader = PyPDF2.PdfReader(io.BytesIO(uploaded.read()))
                text   = ' '.join(p.extract_text() or '' for p in reader.pages)

            elif ext in ['.doc', '.docx']:
                import docx2txt, io
                text = docx2txt.process(io.BytesIO(uploaded.read()))

            else:
                messages.error(request, 'Unsupported file type. Use .txt, .pdf, or .docx')
                return redirect('process_document')

        except Exception as e:
            messages.error(request, f'Could not read file: {e}')
            return redirect('process_document')

        if not text.strip():
            messages.error(request, 'File appears to be empty.')
            return redirect('process_document')

        # Run selected operation
        force_offline = request.POST.get('offline_mode') == 'on'
        result = None
        if operation == 'grammar':
            result = check_grammar(text, force_offline=force_offline)
        elif operation == 'translate':
            target = request.POST.get('target_language', 'ur')
            result = translate_text(text, target, force_offline=force_offline)
        elif operation == 'plagiarism':
            docs   = Document.objects.exclude(user=request.user)
            result = check_plagiarism(text, list(docs), force_offline=force_offline)
        elif operation == 'summarize':
            result = summarize_text(text, int(request.POST.get('sentences_count', 3)))

        # Save history
        if result and result.get('success'):
            output = (result.get('corrected') or result.get('translated') or
                      result.get('summary') or f"{result.get('similarity_score', 0)}%")
            EditHistory.objects.create(
                user=request.user, operation=operation,
                input_text=text[:500], output_text=output or '',
                metadata={'source': uploaded.name, 'model': result.get('model', '')}
            )

        context = {
            'result':    result,
            'active_op': operation,
            'filename':  uploaded.name,
            'orig_text': text,
            'supported_langs': SUPPORTED_LANGUAGES,
        }
        return render(request, 'editor/process_document.html', context)

    return render(request, 'editor/process_document.html', {'supported_langs': SUPPORTED_LANGUAGES})


@login_required
def export_result(request):
    if request.method == 'POST':
        content  = request.POST.get('content', '')
        filename = request.POST.get('filename', 'langai_result')
        fmt      = request.POST.get('format', 'txt')

        if fmt == 'txt':
            response = HttpResponse(content, content_type='text/plain')
            response['Content-Disposition'] = f'attachment; filename="{filename}.txt"'
            return response

    return redirect('process_document')

@login_required
def delete_document(request, pk):
    doc = get_object_or_404(Document, pk=pk, user=request.user)
    if request.method == 'POST':
        title = doc.title
        doc.delete()
        messages.success(request, f'"{title}" deleted.')
    return redirect('dashboard')
@login_required
def save_speech_history(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            text = data.get('text', '').strip()
            if text:
                EditHistory.objects.create(
                    user=request.user,
                    operation='speech',
                    input_text='[Voice Input]',
                    output_text=text,
                    metadata={'source': 'Web Speech API'},
                )
                return JsonResponse({'status': 'saved'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error'})