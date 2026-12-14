from django.db import models
from django.contrib.auth.models import AbstractUser

from main.models import Branch

class User(AbstractUser):
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, blank=True, null=True)
    photo = models.ImageField(upload_to='users/', null=True, blank=True)
    

    