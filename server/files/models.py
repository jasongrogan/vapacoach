from django.db import models
from django.conf import settings


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class CoachFile(models.Model):
    VISIBILITY_PUBLIC = 'public'
    VISIBILITY_MEMBERS = 'members'
    VISIBILITY_CHOICES = [
        (VISIBILITY_PUBLIC, 'Public — visible on vapacoach.au'),
        (VISIBILITY_MEMBERS, 'Members only — requires login'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='files')
    file = models.FileField(upload_to='coach-files/%Y/%m/')
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES,
                                  default=VISIBILITY_MEMBERS)

    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL,
                                    on_delete=models.SET_NULL,
                                    null=True, blank=True,
                                    related_name='uploaded_files')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title

    @property
    def size_bytes(self):
        try:
            return self.file.size
        except (FileNotFoundError, ValueError):
            return 0

    @property
    def size_display(self):
        n = self.size_bytes
        for unit in ('B', 'KB', 'MB', 'GB'):
            if n < 1024:
                return f'{n:.0f} {unit}' if unit == 'B' else f'{n:.1f} {unit}'
            n /= 1024
        return f'{n:.1f} TB'
