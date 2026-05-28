from django.contrib import admin
from .models import Category, CoachFile


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'file_count')
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ('order',)

    def file_count(self, obj):
        return obj.files.count()
    file_count.short_description = 'Files'


@admin.register(CoachFile)
class CoachFileAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'visibility', 'uploaded_by',
                    'uploaded_at', 'is_active')
    list_filter = ('visibility', 'category', 'is_active')
    search_fields = ('title', 'description')
    readonly_fields = ('uploaded_by', 'uploaded_at', 'updated_at')
    fieldsets = (
        (None, {'fields': ('title', 'description', 'file', 'category', 'visibility', 'is_active')}),
        ('Audit', {'fields': ('uploaded_by', 'uploaded_at', 'updated_at')}),
    )

    def save_model(self, request, obj, form, change):
        if not obj.pk and not obj.uploaded_by:
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)
