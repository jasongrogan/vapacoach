import csv
from datetime import datetime, time, timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from .models import CoachingSession, CoachProfile, is_head_of_coaching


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


def _by_month(qs):
    out = []
    for r in (qs.annotate(m=TruncMonth('date')).values('m')
              .annotate(sessions=Count('id'), minutes=Sum('duration_minutes')).order_by('m')):
        if r['m'] is None:
            continue
        out.append({'month': r['m'].strftime('%Y-%m'), 'sessions': r['sessions'],
                    'hours': round((r['minutes'] or 0) / 60, 1)})
    return out


def _months_chart(months):
    return {'labels': [m['month'] for m in months],
            'sessions': [m['sessions'] for m in months],
            'hours': [m['hours'] for m in months]}


def _totals(qs):
    agg = qs.aggregate(n=Count('id'), att=Sum('attendee_count'), mins=Sum('duration_minutes'),
                       coaches=Count('coach', distinct=True))
    n = agg['n'] or 0
    att = agg['att'] or 0
    mins = agg['mins'] or 0
    return {
        'total_sessions': n,
        'total_attendees': att,
        'total_hours': round(mins / 60, 1),
        'active_coaches': agg['coaches'] or 0,
        'avg_attendees': round(att / n, 1) if n else 0,
        'avg_minutes': round(mins / n) if n else 0,
    }


def _label_chart(rows, **series):
    d = {'labels': [str(r['label']) for r in rows]}
    for key, field in series.items():
        d[key] = [r[field] for r in rows]
    return d


@login_required
def dashboard(request):
    _require_head(request)
    qs, frm, to = _filtered(request)
    by_coach = _rows(qs, 'coach__username')
    for r in by_coach:
        try:  # usernames the URL pattern can't express (e.g. containing '/') get no link
            r['url'] = reverse('coaching_coach_detail', args=[r['label']])
        except NoReverseMatch:
            r['url'] = ''
    by_type = _rows(qs, 'coaching_type')
    by_skill = _rows(qs, 'skill_level')
    by_month = _by_month(qs)
    charts = {
        'months': _months_chart(by_month),
        'types': _label_chart(by_type, sessions='sessions'),
        'coaches': _label_chart(by_coach, sessions='sessions', attendees='attendees'),
        'skills': _label_chart(by_skill, sessions='sessions'),
    }
    ctx = {
        'from': frm.isoformat() if frm else '',
        'to': to.isoformat() if to else '',
        **_totals(qs),
        'by_coach': by_coach,
        'by_type': by_type,
        'by_skill': by_skill,
        'by_month': by_month,
        'charts': charts,
    }
    return render(request, 'coaching/dashboard.html', ctx)


@login_required
def coach_detail(request, username):
    _require_head(request)
    user = get_object_or_404(get_user_model(), username=username)
    qs, frm, to = _filtered(request)
    qs = qs.filter(coach=user)
    by_month = _by_month(qs)
    recent = [{
        'date': s.date, 'coaching_type': s.coaching_type, 'skill_level': s.skill_level,
        'duration_minutes': s.duration_minutes, 'location': s.location,
        'attendee_count': s.attendee_count,
        'topics': ', '.join(map(str, s.topics_covered or [])),
    } for s in qs.order_by('-date')[:25]]
    ctx = {
        'from': frm.isoformat() if frm else '',
        'to': to.isoformat() if to else '',
        'coach': user,
        'profile': CoachProfile.objects.filter(user=user).first(),
        **_totals(qs),
        'by_type': _rows(qs, 'coaching_type'),
        'by_month': by_month,
        'charts': {'months': _months_chart(by_month)},
        'recent': recent,
    }
    return render(request, 'coaching/coach_detail.html', ctx)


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
