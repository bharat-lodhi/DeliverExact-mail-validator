
# import uuid
# from django.db import models
# from django.utils import timezone

# class MyUser(models.Model):
#     name = models.CharField(max_length=100)
#     email = models.EmailField(unique=True)
#     password = models.CharField(max_length=255)   
#     role = models.CharField(max_length=10, choices=(('admin','Admin'),('user','User')), default='user')
#     credits = models.IntegerField(default=200)  # by default 200 credits
#     created_at = models.DateTimeField(default=timezone.now)

#     def __str__(self):
#         return f"{self.email} ({self.credits} credits)"




# class ValidationSession(models.Model):
#     """Model to store validation sessions for bulk operations"""
#     id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
#     created_at = models.DateTimeField(default=timezone.now)
#     session_type = models.CharField(max_length=20, choices=[
#         ('single', 'Single Email'),
#         ('bulk_file', 'Bulk File'),
#         ('bulk_paste', 'Bulk Paste'),
#     ])
#     total_emails = models.IntegerField(default=0)
#     processed_emails = models.IntegerField(default=0)
#     valid_emails = models.IntegerField(default=0)
#     invalid_emails = models.IntegerField(default=0)
#     disposable_emails = models.IntegerField(default=0)
#     role_based_emails = models.IntegerField(default=0)
#     is_complete = models.BooleanField(default=False)
    
    
#     # user specific ke karne ke liye
#     user = models.ForeignKey(MyUser, on_delete=models.CASCADE, null=False, blank=True)


#     class Meta:
#         ordering = ['-created_at']

#     def __str__(self):
#         return f"{self.session_type} - {self.created_at}"


# class EmailValidation(models.Model):
    
#     user = models.ForeignKey(MyUser, on_delete=models.CASCADE, null=False, blank=True) # ye user specific ke liye
#     """Model to store individual email validation results"""
#     SENDABILITY_CHOICES = [
#         ('safe_to_send', 'Safe to Send'),
#         ('risky', 'Risky'),
#         ('unknown', 'Unknown'),
#     ]

#     session = models.ForeignKey(ValidationSession, on_delete=models.CASCADE, related_name='validations')
#     email = models.EmailField()
#     status = models.CharField(max_length=20, choices=[
#         ('valid', 'Valid'),
#         ('invalid', 'Invalid'),
#         ('disposable', 'Disposable'),
#         ('role_based', 'Role-based'),
#         ('no_mx', 'No MX Record'),
#         ('smtp_failed', 'SMTP Failed'),
#         ('syntax_error', 'Syntax Error'),
#         ('unknown', 'Unknown'),
#     ])
#     reason = models.TextField(blank=True)
#     domain = models.CharField(max_length=255)
#     has_mx_record = models.BooleanField(default=False)
#     smtp_valid = models.BooleanField(default=False)
#     is_disposable = models.BooleanField(default=False)
#     is_role_based = models.BooleanField(default=False)
#     created_at = models.DateTimeField(default=timezone.now)
#     extra_data = models.JSONField(default=dict, blank=True)
#     # New field to store Safe/Risky/Unknown
#     sendability = models.CharField(max_length=20, choices=SENDABILITY_CHOICES, default='unknown')

#     class Meta:
#         ordering = ['email']

#     def __str__(self):
#         return f"{self.email} - {self.status}"


# class DisposableEmailDomain(models.Model):
#     domain = models.CharField(max_length=255, unique=True)
#     added_at = models.DateTimeField(auto_now_add=True)

#     def __str__(self):
#         return self.domain






import uuid
from django.db import models
from django.utils import timezone


from django.contrib.auth.models import AbstractUser



class MyUser(models.Model):
    """Custom user model with role and credit system"""
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=255)
    role = models.CharField(
        max_length=10,
        choices=(('admin', 'Admin'), ('user', 'User')),
        default='user'
    )
    credits = models.IntegerField(default=100)  # default credits per user
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.email} ({self.credits} credits)"


class ValidationSession(models.Model):
    """Model to store validation sessions for bulk operations"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(default=timezone.now)
    session_type = models.CharField(max_length=20, choices=[
        ('single', 'Single Email'),
        ('bulk_file', 'Bulk File'),
        ('bulk_paste', 'Bulk Paste'),
    ])
    total_emails = models.IntegerField(default=0)
    processed_emails = models.IntegerField(default=0)
    valid_emails = models.IntegerField(default=0)
    invalid_emails = models.IntegerField(default=0)
    disposable_emails = models.IntegerField(default=0)
    role_based_emails = models.IntegerField(default=0)
    is_complete = models.BooleanField(default=False)

    # user specific session
    user = models.ForeignKey(MyUser, on_delete=models.CASCADE)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.session_type} - {self.created_at}"


class EmailValidation(models.Model):
    """Model to store individual email validation results"""

    SENDABILITY_CHOICES = [
        ('safe_to_send', 'Safe to Send'),
        ('risky', 'Risky'),
        ('unknown', 'Unknown'),
    ]

    STATUS_CHOICES = [
        ('valid', 'Valid'),
        ('invalid', 'Invalid'),
        ('disposable', 'Disposable'),
        ('role_based', 'Role-based'),
        ('no_mx', 'No MX Record'),
        ('smtp_failed', 'SMTP Failed'),
        ('syntax_error', 'Syntax Error'),
        ('unknown', 'Unknown'),
    ]

    user = models.ForeignKey(MyUser, on_delete=models.CASCADE)  # user specific
    session = models.ForeignKey(
        ValidationSession,
        on_delete=models.CASCADE,
        related_name='validations'
    )
    email = models.EmailField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unknown')
    sendability = models.CharField(max_length=20, choices=SENDABILITY_CHOICES, default='unknown')
    reason = models.TextField(blank=True)
    domain = models.CharField(max_length=255, blank=True, null=True)
    has_mx_record = models.BooleanField(default=False)
    smtp_valid = models.BooleanField(default=False)
    is_disposable = models.BooleanField(default=False)
    is_role_based = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    extra_data = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['email']

    def __str__(self):
        return f"{self.email} - {self.status}"


class DisposableEmailDomain(models.Model):
    """List of known disposable email domains"""
    domain = models.CharField(max_length=255, unique=True)
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.domain
