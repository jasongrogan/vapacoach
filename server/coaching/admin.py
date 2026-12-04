from django.contrib import admin

from .models import CoachingSession, CoachProfile, SessionAttendee


@admin.register(CoachProfile)
class CoachProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'club', 'tpa_coach_id')
    search_fields = ('user__username', 'club', 'tpa_coach_id')


class SessionAttendeeInline(admin.TabularInline):
    model = SessionAttendee
    extra = 0


@admin.register(CoachingSession)
class CoachingSessionAdmin(admin.ModelAdmin):
    list_display = ('coach', 'coaching_type', 'date', 'attendee_count', 'source')
    list_filter = ('coaching_type', 'skill_level', 'date', 'coach')
    search_fields = ('coach__username', 'location', 'notes')
    date_hierarchy = 'date'
    inlines = [SessionAttendeeInline]
    readonly_fields = ('server_created_at', 'server_updated_at')
