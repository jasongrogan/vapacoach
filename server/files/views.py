from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, render

from .models import CoachFile


def api_public_files(request):
    qs = (CoachFile.objects
          .filter(is_active=True, visibility=CoachFile.VISIBILITY_PUBLIC)
          .select_related('category')
          .order_by('-uploaded_at')[:24])
    files = [{
        'id': f.id,
        'title': f.title,
        'category': f.category.name if f.category else '',
        'url': f.file.url,
        'size': f.size_display,
    } for f in qs]
    return JsonResponse({'files': files})


@login_required
def dashboard(request):
    files = (CoachFile.objects
             .filter(is_active=True)
             .select_related('category')
             .order_by('category__order', '-uploaded_at'))
    return render(request, 'files/dashboard.html', {'files': files})


@login_required
def download(request, pk):
    f = get_object_or_404(CoachFile, pk=pk, is_active=True)
    if f.visibility == CoachFile.VISIBILITY_MEMBERS and not request.user.is_authenticated:
        raise Http404
    try:
        return FileResponse(f.file.open('rb'), as_attachment=True,
                            filename=f.file.name.split('/')[-1])
    except FileNotFoundError:
        raise Http404
