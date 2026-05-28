from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import CoachFile


def _file_url(f):
    """Public-facing URL for a CoachFile — always routed through the view
    so visibility rules are enforced (no direct /media/ access)."""
    return reverse('file_download', args=[f.pk])


def api_public_files(request):
    qs = (CoachFile.objects
          .filter(is_active=True, visibility=CoachFile.VISIBILITY_PUBLIC)
          .select_related('category')
          .order_by('-uploaded_at')[:24])
    files = [{
        'id': f.id,
        'title': f.title,
        'category': f.category.name if f.category else '',
        'url': _file_url(f),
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


def file_download(request, pk):
    """Single download endpoint. Public files are served to anyone;
    members-only files redirect to login if the user is anonymous."""
    f = get_object_or_404(CoachFile, pk=pk, is_active=True)
    if f.visibility == CoachFile.VISIBILITY_MEMBERS and not request.user.is_authenticated:
        return redirect(f'/members/login/?next={request.path}')
    try:
        return FileResponse(f.file.open('rb'), as_attachment=True,
                            filename=f.file.name.split('/')[-1])
    except FileNotFoundError:
        raise Http404
