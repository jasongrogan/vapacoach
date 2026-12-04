from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

COACHING_TYPES = [
    '10m Air Pistol', '10m Air Rifle', '25m Sport Pistol',
    '25m Rapid Fire Pistol', '25m Standard Pistol', '25m Centre Fire Pistol',
    '50m Free Pistol', '50m Rifle 3 Positions', '50m Rifle Prone',
    'Shooting Fundamentals', 'Dry-Fire Practice', 'Mental Performance',
    'Competition Preparation', 'Safety Briefing', 'Junior Development',
    'Range Officer Training',
]
SKILL_LEVELS = ['Beginner', 'Intermediate', 'Advanced', 'Elite / Master']
SOURCES = ['api', 'email']

HEAD_GROUP = 'Head of Coaching'


def is_head_of_coaching(user):
    return bool(user and user.is_authenticated and (
        user.is_staff or user.groups.filter(name=HEAD_GROUP).exists()))


def validate_coaching_type(value):
    if value not in COACHING_TYPES:
        raise ValidationError('Unknown coaching type: %(v)s', params={'v': value})


class CoachProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='coach_profile')
    club = models.CharField(max_length=120, blank=True)
    tpa_coach_id = models.CharField(max_length=60, blank=True)

    def __str__(self):
        return f'Profile: {self.user.get_username()}'


class CoachingSession(models.Model):
    coach = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='coaching_sessions')
    client_uuid = models.UUIDField()
    coaching_type = models.CharField(max_length=60, validators=[validate_coaching_type],
                                     choices=[(t, t) for t in COACHING_TYPES])
    skill_level = models.CharField(max_length=30,
                                   choices=[(s, s) for s in SKILL_LEVELS])
    date = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField()
    location = models.CharField(max_length=200, blank=True)
    attendee_count = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    topics_covered = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=10, default='api',
                              choices=[(s, s) for s in SOURCES])
    server_created_at = models.DateTimeField(auto_now_add=True)
    server_updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('coach', 'client_uuid')
        ordering = ['-date']

    def __str__(self):
        return f'{self.coach} - {self.coaching_type} - {self.date:%Y-%m-%d}'


class SessionAttendee(models.Model):
    session = models.ForeignKey(CoachingSession, on_delete=models.CASCADE,
                                related_name='attendees')
    name = models.CharField(max_length=200)
    note = models.CharField(max_length=500, blank=True)

    def __str__(self):
        return self.name
