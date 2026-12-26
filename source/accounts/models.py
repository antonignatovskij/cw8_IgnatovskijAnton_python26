from django.contrib.auth.models import AbstractUser
from django.db import models

# Create your models here.

class User(AbstractUser):
    avatar = models.ImageField(null=True, blank=True, upload_to='user_pics', verbose_name='Аватар')

    def __str__(self):
        return f'User - {self.pk}: Профиль пользователя {self.username[:30]}'

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'