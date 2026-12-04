import datetime

from django.db import transaction
from rest_framework import serializers

from .models import (COACHING_TYPES, SKILL_LEVELS, SOURCES, CoachingSession,
                     SessionAttendee, is_head_of_coaching)


def coach_summary(user):
    return {
        'username': user.get_username(),
        'full_name': user.get_full_name(),
        'email': user.email,
        'is_head_of_coaching': is_head_of_coaching(user),
    }


class MeSerializer(serializers.Serializer):
    def to_representation(self, user):
        profile = getattr(user, 'coach_profile', None)
        data = coach_summary(user)
        data['club'] = profile.club if profile else ''
        data['tpa_coach_id'] = profile.tpa_coach_id if profile else ''
        return {k: data[k] for k in ('username', 'full_name', 'email', 'club',
                                     'tpa_coach_id', 'is_head_of_coaching')}


class AttendeeSerializer(serializers.ModelSerializer):
    note = serializers.CharField(required=False, allow_blank=True, default='')

    class Meta:
        model = SessionAttendee
        fields = ['name', 'note']


class CoachingSessionSerializer(serializers.ModelSerializer):
    attendees = AttendeeSerializer(many=True, required=False)
    coaching_type = serializers.ChoiceField(choices=COACHING_TYPES)
    skill_level = serializers.ChoiceField(choices=SKILL_LEVELS)
    source = serializers.ChoiceField(choices=SOURCES, required=False, default='api')
    date = serializers.DateTimeField(default_timezone=datetime.timezone.utc)
    server_created_at = serializers.DateTimeField(read_only=True, default_timezone=datetime.timezone.utc)
    server_updated_at = serializers.DateTimeField(read_only=True, default_timezone=datetime.timezone.utc)
    coach = serializers.CharField(source='coach.username', read_only=True)
    topics_covered = serializers.ListField(child=serializers.CharField(),
                                           required=False)

    class Meta:
        model = CoachingSession
        fields = ['id', 'client_uuid', 'coach', 'coaching_type', 'skill_level',
                  'date', 'duration_minutes', 'location', 'attendee_count',
                  'notes', 'topics_covered', 'attendees', 'source',
                  'server_created_at', 'server_updated_at']
        read_only_fields = ['id', 'coach', 'server_created_at', 'server_updated_at']
        # Disable the auto unique-together validator: POST is an upsert.
        validators = []

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['client_uuid'] = str(instance.client_uuid).lower()
        return data

    @transaction.atomic
    def save_for(self, coach):
        """Upsert on (coach, client_uuid). Returns (instance, created)."""
        data = dict(self.validated_data)
        attendees = data.pop('attendees', None)
        client_uuid = data.pop('client_uuid')
        obj, created = CoachingSession.objects.update_or_create(
            coach=coach, client_uuid=client_uuid, defaults=data)
        if attendees is not None:
            obj.attendees.all().delete()
            SessionAttendee.objects.bulk_create(
                [SessionAttendee(session=obj, **a) for a in attendees])
        return obj, created
