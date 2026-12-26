import uuid

from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db import models

# Create your models here.

PRIVATE_LEVEL_CHOICES = [
    ('COMMON', 'Общий'),
    ('HIDDEN', 'Скрытый'),
    ('LINK_ONLY', 'Доступ по ссылке'),
    ('PRIVATE', 'Приватный'),
]

class File(models.Model):
    file = models.FileField(null=False, blank=False, upload_to='user_files', verbose_name='Файл')
    description = models.TextField(max_length=500, null=False, blank=False, verbose_name='Подпись к файлу')
    author = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='files',
        verbose_name='Автор'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    downloads_counter = models.IntegerField(null=True, blank=True, default=0, validators=[MinValueValidator(0)], verbose_name='Счетчик скачиваний')
    private_level = models.CharField(null=False, blank=False, choices=PRIVATE_LEVEL_CHOICES, default='COMMON')
    share_token = models.UUIDField(null=True, blank=True, unique=True, editable=False)

    def save(self, *args, **kwargs):
        if self.private_level == 'LINK_ONLY':
            if self.share_token is None:
                self.share_token = uuid.uuid4()
        else:
            self.share_token = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f'File - {self.pk}: {self.description[:30]}'

    class Meta:
        verbose_name = 'Файл'
        verbose_name_plural = 'Файлы'
        permissions = [
            ('edit', 'Право изменить файл'),
            ('delete', 'Право удалить файл'),
            ('view', 'скачивать и просматривать любые файлы')
        ]

class PrivateFileAccess(models.Model):
    user = models.ForeignKey(get_user_model(), on_delete=models.CASCADE, related_name='access_to_file')
    file = models.ForeignKey(File, on_delete=models.CASCADE, related_name='private_users')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'file'],
                name='unique_private_file_access',
            ),
        ]
