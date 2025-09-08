from django import forms
from django.core.exceptions import ValidationError
import re


class SingleEmailForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address to validate',
            'required': True
        }),
        help_text='Enter a single email address for validation'
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Basic regex validation
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(pattern, email):
                raise ValidationError('Please enter a valid email address')
        return email


class BulkFileForm(forms.Form):
    file = forms.FileField(
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.csv,.xlsx',
            'required': True
        }),
        help_text='Upload a CSV or Excel file with email addresses'
    )

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Check file size (10MB max)
            if file.size > 10 * 1024 * 1024:
                raise ValidationError('File size cannot exceed 10MB')
            
            # Check file extension
            allowed_extensions = ['.csv', '.xlsx']
            file_extension = '.' + file.name.split('.')[-1].lower()
            if file_extension not in allowed_extensions:
                raise ValidationError('Only CSV and Excel files are allowed')
        return file


class BulkPasteForm(forms.Form):
    emails = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 10,
            'placeholder': 'Paste email addresses here (one per line or comma/space separated)',
            'required': True
        }),
        help_text='Paste multiple email addresses separated by new lines, commas, or spaces'
    )

    def clean_emails(self):
        emails_text = self.cleaned_data.get('emails')
        if emails_text:
            # Split by various delimiters
            import re
            emails = re.split(r'[,\s\n\r]+', emails_text.strip())
            emails = [email.strip() for email in emails if email.strip()]
            
            if len(emails) > 20000:  # Limit to 1000 emails
                raise ValidationError('Cannot process more than 1000 emails at once')
            
            # Basic validation for each email
            valid_emails = []
            for email in emails:
                pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if re.match(pattern, email):
                    valid_emails.append(email.lower())
            
            if not valid_emails:
                raise ValidationError('No valid email addresses found')
            
            return valid_emails
        return []