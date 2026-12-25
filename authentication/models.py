from django.db import models
from django.contrib.auth.models import User
import uuid

class EmailVerificationCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user.username} - {self.code}'

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('loan_manager', 'Loan Manager'),
        ('admin', 'Administrator'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='loan_manager')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f'{self.user.username} - {self.get_role_display()}'
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_loan_manager(self):
        return self.role == 'loan_manager'

