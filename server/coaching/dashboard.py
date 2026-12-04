import csv
from datetime import datetime, time, timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .models import CoachingSession, is_head_of_coaching


def _parse_date(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None


def _filtered(request):
    frm = _parse_date(request.GET.get('from'))
    to = _parse_date(request.GET.get('to'))
    qs = CoachingSession.objects.all()
    tz = timezone.get_current_timezone()
    if frm:
        qs = qs.filter(date__gte=timezone.make_aware(datetime.combine(frm, time.min), tz))
    if to:
        qs = qs.filter(date__lt=timezone.make_aware(
            datetime.combine(to + timedelta(days=1), time.min), tz))
    return qs, frm, to


def _require_head(request):
    if not is_head_of_coaching(request.user):
        raise PermissionDenied


def _rows(qs, field):
    rows = []
    for r in qs.values(field).annotate(sessions=Count('id'),
                                       attendees=Sum('attendee_count'),
                                       minutes=Sum('duration_minutes')).order_by('-sessions'):
        rows.append({'label': r[field], 'sessions': r['sessions'],
                     'attendees': r['attendees'] or 0,
                     'hours': round((r['minutes'] or 0) / 60, 1)})
    top = max((r['sessions'] for r in rows), default=0)
    for r in rows:
        r['pct'] = int(r['sessions'] * 100 / top) if top else 0
    return rows


@login_required
def dashboard(request):
    _require_head(request)
    qs, frm, to = _filtered(request)
    agg = qs.aggregate(n=Count('id'), att=Sum('attendee_count'), mins=Sum('duration_minutes'))
    ctx = {
        'from': frm.isoformat() if frm else '',
        'to': to.isoformat() if to else '',
        'total_sessions': agg['n'] or 0,
        'total_attendees': agg['att'] or 0,
        'total_hours': round((agg['mins'] or 0) / 60, 1),
        'by_coach': _rows(qs, 'coach__username'),
        'by_type': _rows(qs, 'coaching_type'),
    }
    return render(request, 'coaching/dashboard.html', ctx)


def _safe(v):
    # Neutralise CSV/formula injection from free-text fields.
    v = '' if v is None else str(v)
    return "'" + v if v[:1] in ('=', '+', '-', '@', '\t', '\r') else v


@login_required
def export_csv(request):
    _require_head(request)
    qs, _, _ = _filtered(request)
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = 'attachment; filename="coaching-sessions.csv"'
    w = csv.writer(resp)
    w.writerow(['coach', 'coaching_type', 'skill_level', 'date', 'duration_minutes',
                'location', 'attendee_count', 'topics', 'source', 'notes'])
    for s in qs.select_related('coach'):
        w.writerow([_safe(s.coach.username), s.coaching_type, s.skill_level,
                    s.date.isoformat(), s.duration_minutes, _safe(s.location),
                    s.attendee_count, _safe('; '.join(map(str, s.topics_covered))),
                    s.source, _safe(s.notes)])
    return resp
