from django.contrib import admin
from .models import ValidationSession, EmailValidation


@admin.register(ValidationSession)
class ValidationSessionAdmin(admin.ModelAdmin):
    list_display = ['id', 'session_type', 'total_emails', 'processed_emails', 'is_complete', 'created_at']
    list_filter = ['session_type', 'is_complete', 'created_at']
    readonly_fields = ['id', 'created_at']


@admin.register(EmailValidation)
class EmailValidationAdmin(admin.ModelAdmin):
    list_display = ['email', 'status', 'domain', 'has_mx_record', 'smtp_valid', 'is_disposable', 'is_role_based', 'created_at']
    list_filter = ['status', 'has_mx_record', 'smtp_valid', 'is_disposable', 'is_role_based', 'created_at']
    search_fields = ['email', 'domain']
    readonly_fields = ['created_at']