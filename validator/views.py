from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import TemplateView, FormView
from django.http import JsonResponse, HttpResponse
from django.urls import reverse
from django.contrib import messages
from django.conf import settings
import csv, re, pandas as pd

from .models import ValidationSession, EmailValidation
from .forms import SingleEmailForm, BulkFileForm, BulkPasteForm
from .tasks import validate_email_task
from celery.result import AsyncResult
from email_validator.celery import app
from django.contrib.auth.hashers import make_password
from .models import MyUser
from django.contrib.auth.hashers import check_password
from django.contrib.auth import logout as django_logout



def logout(request):
    django_logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("/validator/login/")


def register(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if MyUser.objects.filter(email=email).exists():
            messages.error(request, "Email already registered!")
            return redirect("/validator/register/")

        MyUser.objects.create(
            name=name,
            email=email,
            password=make_password(password),
        )

        messages.success(request, "Registration successful! Please login.")
        return redirect("/validator/login/")

    return render(request, "landing/register.html")




def login(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")

        try:
            user = MyUser.objects.get(email=email)
        except MyUser.DoesNotExist:
            messages.error(request, "Invalid email or password!")
            return redirect("/validator/login/")

        if check_password(password, user.password):
            request.session["user_id"] = user.id
            request.session["user_name"] = user.name
            request.session["user_email"] = user.email
            request.session["role"] = user.role
            request.session["role"] = user.credits
            request.session.set_expiry(86400)  # 24 hr

            messages.success(request, f"Welcome {user.name}!")

            if user.role == "admin":
                return redirect("/admin_deshboard/adminhome/")
            else:
                return redirect("/validator/")
        else:
            messages.error(request, "Invalid email or password!")
            return redirect("/validator/login/")

    return render(request, "landing/login.html")


# ------------------------
# Validation Views
# ------------------------

# Add this to your views.py
class UserInfoMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context['userinfo'] = MyUser.objects.get(id=self.request.session["user_id"])
        except MyUser.DoesNotExist:
            context['userinfo'] = None
        return context
    

def validate_email_view(request):
    email = request.GET.get('email')
    if not email:
        return JsonResponse({'error': 'Email parameter missing'}, status=400)

    user = get_object_or_404(MyUser, id=request.session["user_id"])

    # ✅ Check credits
    if user.credits < 1:
        return JsonResponse({'error': 'Not enough credits'}, status=402)



    # Create session
    session = ValidationSession.objects.create(
        session_type='single',
        user_id=user.id,
        total_emails=1,
    )

    email_obj = EmailValidation.objects.create(
        session=session,
        email=email,
        status='unknown',
        reason='Pending validation',
        domain=email.split('@')[-1],
        user_id=request.session["user_id"]
    )

    task = validate_email_task.delay(email_obj.id, user.id)
    return JsonResponse({'task_id': task.id, 'message': 'Email validation started'})


class HomeView(UserInfoMixin,TemplateView):
    template_name = 'validator/home.html'

    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recent_sessions'] = ValidationSession.objects.filter(
            user_id=self.request.session["user_id"],
            is_complete=True
        ).order_by('-created_at')[:5]
        # # Get the user object directly instead of a QuerySet
        # try:
        #     context['userinfo'] = MyUser.objects.get(id=self.request.session["user_id"])
        # except MyUser.DoesNotExist:
        #     context['userinfo'] = None
         
        return context


class SingleEmailView(UserInfoMixin,FormView):
    template_name = 'validator/single.html'
    form_class = SingleEmailForm

    def form_valid(self, form):
        email = form.cleaned_data['email']
        user = get_object_or_404(MyUser, id=self.request.session["user_id"])

        # ✅ Check credits
        if user.credits < 1:
            messages.error(self.request, "Not enough credits!")
            return redirect("validator:home")
        

        session = ValidationSession.objects.create(
            session_type='single',
            total_emails=1,
            user_id=user.id
        )

        email_obj = EmailValidation.objects.create(
            session=session,
            email=email,
            status='unknown',
            reason='Pending validation',
            domain=email.split('@')[-1],
            user_id=self.request.session["user_id"]
        )

        validate_email_task.delay(email_obj.id, user.id)


        return redirect('validator:session_progress', session_id=session.id)


class BulkFileView(UserInfoMixin,FormView):
    template_name = 'validator/bulk_file.html'
    form_class = BulkFileForm

    def form_valid(self, form):
        file = form.cleaned_data['file']
        user = get_object_or_404(MyUser, id=self.request.session["user_id"])

        try:
            if file.name.endswith('.csv'):
                df = pd.read_csv(file)
            else:
                df = pd.read_excel(file)

            if df.empty:
                messages.error(self.request, 'File is empty')
                return self.form_invalid(form)

            email_col = None
            for col in df.columns:
                if 'email' in col.lower() or 'mail' in col.lower():
                    email_col = col
                    break
            if email_col is None:
                email_col = df.columns[0]

            pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
            valid_rows = []
            for _, row in df.iterrows():
                email_value = str(row[email_col]).strip()
                if re.match(pattern, email_value):
                    extra_data = {k: v for k, v in row.to_dict().items() if k != email_col and pd.notna(v)}
                    valid_rows.append({"email": email_value, "extra_data": extra_data})

            if not valid_rows:
                messages.error(self.request, 'No valid email addresses found')
                return self.form_invalid(form)

            if len(valid_rows) > settings.MAX_BULK_EMAILS:
                valid_rows = valid_rows[:settings.MAX_BULK_EMAILS]
                messages.warning(self.request, f'Limited to first {settings.MAX_BULK_EMAILS} emails')

            # ✅ Check credits
            if user.credits < len(valid_rows):
                messages.error(self.request, f"Not enough credits! You have {user.credits}, need {len(valid_rows)}.")
                return redirect("validator:home")


            session = ValidationSession.objects.create(
                session_type='bulk_file',
                total_emails=len(valid_rows),
                user_id=user.id
            )

            for row_data in valid_rows:
                email_obj = EmailValidation.objects.create(
                    session=session,
                    email=row_data["email"],
                    status='unknown',
                    reason='Pending validation',
                    domain=row_data["email"].split('@')[-1],
                    extra_data=row_data["extra_data"] if row_data["extra_data"] else {},
                    user_id=self.request.session["user_id"]
                )
                
                validate_email_task.delay(email_obj.id, user.id)
                

            return redirect('validator:session_progress', session_id=session.id)

        except Exception as e:
            messages.error(self.request, f'Error processing file: {str(e)}')
            return self.form_invalid(form)


class BulkPasteView(UserInfoMixin,FormView):
    template_name = 'validator/bulk_paste.html'
    form_class = BulkPasteForm

    def form_valid(self, form):
        raw_emails = form.cleaned_data['emails']
        user = get_object_or_404(MyUser, id=self.request.session["user_id"])

        if isinstance(raw_emails, str):
            emails_list = re.split(r'[,\s\n\r]+', raw_emails.strip())
        else:
            emails_list = raw_emails

        pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
        valid_emails = [str(e).strip() for e in emails_list if re.match(pattern, str(e))]

        if not valid_emails:
            messages.error(self.request, 'No valid emails found')
            return self.form_invalid(form)

        if len(valid_emails) > settings.MAX_BULK_EMAILS:
            valid_emails = valid_emails[:settings.MAX_BULK_EMAILS]
            messages.warning(self.request, f'Limited to first {settings.MAX_BULK_EMAILS} emails')

        # ✅ Check credits
        if user.credits < len(valid_emails):
            messages.error(self.request, f"Not enough credits! You have {user.credits}, need {len(valid_emails)}.")
            return redirect("validator:home")

        session = ValidationSession.objects.create(
            session_type='bulk_paste',
            total_emails=len(valid_emails),
            user_id=user.id
        )

        for email in valid_emails:
            email_obj = EmailValidation.objects.create(
                session=session,
                email=email,
                status='unknown',
                reason='Pending validation',
                domain=email.split('@')[-1],
                user_id=self.request.session["user_id"]
            )
            
            validate_email_task.delay(email_obj.id, user.id)


        return redirect('validator:session_progress', session_id=session.id)


class SessionProgressView(UserInfoMixin,TemplateView):
    """
    Renders the progress page for a session. The page contains JS which polls `session_status`.
    """
    template_name = 'validator/session_progress.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        session_id = kwargs.get('session_id')
        # pass useful URLs to JS
        ctx['session_id'] = session_id
        ctx['status_url'] = reverse('validator:session_status', kwargs={'session_id': session_id})
        ctx['results_url'] = reverse('validator:results', kwargs={'session_id': session_id})
        ctx['download_url'] = reverse('validator:download', kwargs={'session_id': session_id})
        return ctx


class ResultsView(UserInfoMixin,TemplateView):
    template_name = 'validator/results.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session_id = kwargs['session_id']
        # session = get_object_or_404(ValidationSession, id=session_id)
        session = get_object_or_404(
                ValidationSession, 
                id=session_id, 
                user_id = self.request.session["user_id"]
            )
                    
        context['session'] = session
        context['validations'] = session.validations.all()
        return context


# class DownloadResultsView(UserInfoMixin,TemplateView):
#     def get(self, request, session_id):
#         # session = get_object_or_404(ValidationSession, id=session_id)
#         session = get_object_or_404(
#             ValidationSession, 
#             id=session_id, 
#             user_id=self.request.session["user_id"]
#         )

#         validations = session.validations.all()

#         # Collect all extra_data keys (ignore email duplicates)
#         all_extra_keys = set()
#         for v in validations:
#             if getattr(v, 'extra_data', None):
#                 for key in v.extra_data.keys():
#                     if 'email' not in key.lower():  # skip email-like columns
#                         all_extra_keys.add(key)

#         all_extra_keys = list(all_extra_keys)

#         # CSV header (include Sendability / Sendability status)
#         base_headers = [
#             'Email', 'Status', 'Sendability', 'Reason', 'Domain',
#             'Has MX Record', 'SMTP Valid', 'Is Disposable', 'Is Role Based'
#         ]
#         headers = all_extra_keys + base_headers if all_extra_keys else base_headers

#         # Prepare CSV response
#         response = HttpResponse(content_type='text/csv')
#         response['Content-Disposition'] = f'attachment; filename="email_validation_results_{session_id}.csv"'
#         writer = csv.writer(response)
#         writer.writerow(headers)

#         # Write rows
#         for v in validations:
#             row_data = []
#             if all_extra_keys:
#                 for key in all_extra_keys:
#                     row_data.append(v.extra_data.get(key, '') if v.extra_data else '')
#             row_data.extend([
#                 v.email,
#                 v.status,
#                 v.sendability,
#                 v.reason,
#                 v.domain,
#                 v.has_mx_record,
#                 v.smtp_valid,
#                 v.is_disposable,
#                 v.is_role_based
#             ])
#             writer.writerow(row_data)

#         return response


class DownloadResultsView(UserInfoMixin, TemplateView):
    def get(self, request, session_id):
        user = MyUser.objects.get(id=request.session["user_id"])
        is_admin = user.role == 'admin'

        if is_admin:
            session = get_object_or_404(ValidationSession, id=session_id)
        else:
            session = get_object_or_404(
                ValidationSession, 
                id=session_id, 
                user_id=request.session["user_id"]
            )

        validations = session.validations.all()

        # Collect all extra_data keys
        all_extra_keys = set()
        for v in validations:
            if getattr(v, 'extra_data', None):
                for key in v.extra_data.keys():
                    if 'email' not in key.lower():  # skip email-like columns
                        all_extra_keys.add(key)
        all_extra_keys = list(all_extra_keys)

        # CSV headers
        base_headers = [
            'Email', 
            'Status', 
            'Sendability',
        ]
        if is_admin:
            base_headers.append('Reason')  # reason only for admin
        base_headers.extend([
            'Domain',
            'Has MX Record', 
            'SMTP Valid', 
            'Is Disposable', 
            'Is Role Based'
        ])
        headers = all_extra_keys + base_headers if all_extra_keys else base_headers

        # Prepare CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="email_validation_results_{session_id}.csv"'
        writer = csv.writer(response)
        writer.writerow(headers)

        # Write rows
        for v in validations:
            row_data = []
            for key in all_extra_keys:
                row_data.append(v.extra_data.get(key, '') if v.extra_data else '')
            
            row_data.extend([
                v.email,
                v.status,
                v.sendability,
            ])
            if is_admin:
                row_data.append(v.reason)  # include reason for admin
            row_data.extend([
                v.domain,
                v.has_mx_record,
                v.smtp_valid,
                v.is_disposable,
                v.is_role_based
            ])
            writer.writerow(row_data)

        return response



# -------------------------
# AJAX endpoints
# -------------------------
def check_task_status(request, task_id):
    res = AsyncResult(task_id, app=app)
    if res.ready():
        return JsonResponse({'status': 'SUCCESS', 'result': res.result})
    else:
        return JsonResponse({'status': 'PENDING'})


def session_status(request, session_id):
    """
    Return progress and last few validations for a session.
    """
    # session = get_object_or_404(ValidationSession, id=session_id)
    session = get_object_or_404(
            ValidationSession,
            id=session_id, 
            user_id=request.session["user_id"]
        )

    validations = list(session.validations.order_by('-created_at').values(
        'email', 'status', 'sendability', 'reason', 'domain', 'has_mx_record', 'smtp_valid', 'is_disposable', 'is_role_based'
    )[:20])  # return last 20 validations

    data = {
        'session_id': str(session.id),
        'total_emails': session.total_emails,
        'processed_emails': session.processed_emails,
        'valid_emails': session.valid_emails,
        'invalid_emails': session.invalid_emails,
        'disposable_emails': session.disposable_emails,
        'role_based_emails': session.role_based_emails,
        'is_complete': session.is_complete,
        'recent_validations': validations
    }
    return JsonResponse(data)


class AllTasksView(UserInfoMixin,TemplateView):
    template_name = 'validator/all_tasks.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # ctx['sessions'] = ValidationSession.objects.order_by('-created_at')[:200]
        ctx['sessions'] = ValidationSession.objects.filter(
                    user_id=self.request.session["user_id"]
                ).order_by('-created_at')[:200]

        return ctx



# def download_safe_to_send(request, session_id):
#     # session = get_object_or_404(ValidationSession, id=session_id)
#     session = get_object_or_404(
#             ValidationSession, 
#             id=session_id, 
#             user_id=request.session["user_id"]
#         )

    
#     validations = session.validations.all()

#     # Default rule for Safe to Send
#     safe_emails = [
#         v for v in validations
#         if v.status == 'valid' and v.smtp_valid
#     ]

#     # Collect all extra_data keys
#     all_extra_keys = set()
#     for v in safe_emails:
#         if v.extra_data:
#             all_extra_keys.update(v.extra_data.keys())
#     all_extra_keys = list(all_extra_keys)

#     # CSV headers
#     base_headers = [
#         'Email', 'Status', 'Reason', 'Domain', 'Has MX Record',
#         'SMTP Valid', 'Is Disposable', 'Is Role Based'
#     ]
#     headers = all_extra_keys + base_headers if all_extra_keys else base_headers

#     # Response
#     response = HttpResponse(content_type='text/csv')
#     response['Content-Disposition'] = f'attachment; filename="safe_to_send_{session_id}.csv"'
#     writer = csv.writer(response)
#     writer.writerow(headers)

#     for v in safe_emails:
#         row_data = []
#         for key in all_extra_keys:
#             row_data.append(v.extra_data.get(key, '') if v.extra_data else '')

#         row_data.extend([
#             v.email,
#             v.status,
#             v.reason,
#             v.domain,
#             v.has_mx_record,
#             v.smtp_valid,
#             v.is_disposable,
#             v.is_role_based
#         ])
#         writer.writerow(row_data)

#     return response





def download_safe_to_send(request, session_id):
    user = MyUser.objects.get(id=request.session["user_id"])
    is_admin = user.role == 'admin'

    # Admin ke liye user filter hata do
    if is_admin:
        session = get_object_or_404(ValidationSession, id=session_id)
    else:
        session = get_object_or_404(
            ValidationSession, 
            id=session_id, 
            user_id=user.id
        )

    validations = session.validations.filter(status='valid', smtp_valid=True)

    # Collect all extra_data keys (ignore email-like keys)
    all_extra_keys = set()
    for v in validations:
        if getattr(v, 'extra_data', None):
            for key in v.extra_data.keys():
                if 'email' not in key.lower():
                    all_extra_keys.add(key)
    all_extra_keys = list(all_extra_keys)

    # CSV headers
    base_headers = ['Email', 'Status']
    if is_admin:
        base_headers.append('Reason')
    base_headers.extend([
        'Domain',
        'Has MX Record',
        'SMTP Valid',
        'Is Disposable',
        'Is Role Based'
    ])
    headers = all_extra_keys + base_headers if all_extra_keys else base_headers

    # Prepare CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="safe_to_send_{session_id}.csv"'
    writer = csv.writer(response)
    writer.writerow(headers)

    # Write rows
    for v in validations:
        row_data = []
        for key in all_extra_keys:
            row_data.append(v.extra_data.get(key, '') if v.extra_data else '')

        row_data.extend([
            v.email,
            v.status,
        ])
        if is_admin:
            row_data.append(v.reason)
        row_data.extend([
            v.domain,
            v.has_mx_record,
            v.smtp_valid,
            v.is_disposable,
            v.is_role_based
        ])
        writer.writerow(row_data)

    return response
