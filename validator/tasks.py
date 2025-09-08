# from email_validator.celery import app
# from .services import EmailValidatorService
# from .models import ValidationSession, EmailValidation
# from django.db import transaction
# from django.db.models import F
# from django.db import close_old_connections
# from .models import MyUser



# def classify_sendability(result: dict) -> str:
#     """
#     Map SMTP/result info to one of 'safe_to_send', 'risky', 'unknown'.
#     """
#     smtp_code = result.get('smtp_code')
#     smtp_msg = (result.get('smtp_message') or '').lower()

#     if result.get('smtp_valid'):
#         return 'safe_to_send'

#     risky_codes = {421, 450, 451, 452, 530, 538}
#     if smtp_code in risky_codes:
#         return 'risky'

#     risky_terms = [
#         '4.2.1', 'rate limit', 'rate-lim', 'greylist', 'greylisting',
#         'blocked', 'blacklist', 'blacklisted', 'authentication required',
#         'encryption required', 'refused', 'denied', 'policy', 'temporar'
#     ]
#     if any(term in smtp_msg for term in risky_terms):
#         return 'risky'

#     return 'unknown'


# @app.task(bind=True)
# def validate_email_task(self, email_id, user_id):
#     """
#     Celery task to validate a single email by ID.
#     NOTE: Credits are deducted in views.py, NOT here.
#     """
#     close_old_connections()

#     try:
#         email_obj = EmailValidation.objects.select_related("session").get(
#             id=email_id,
#             user_id=user_id
#         )
#     except EmailValidation.DoesNotExist:
#         return None
    
#     try:
#         user = MyUser.objects.get(id=user_id)
#     except MyUser.DoesNotExist:
#         return None

#     service = EmailValidatorService()
#     result = service.validate_email(email_obj.email)
#     # result = service.validate_and_save(user, email_obj.session, email_obj.email)


#     # --- Update email record ---
#     email_obj.status = result.get('status', 'unknown')
#     email_obj.reason = result.get('reason', '')
#     email_obj.domain = result.get('domain', email_obj.domain)
#     email_obj.has_mx_record = bool(result.get('has_mx_record', False))
#     email_obj.smtp_valid = bool(result.get('smtp_valid', False))
#     email_obj.is_disposable = bool(result.get('is_disposable', False))
#     email_obj.is_role_based = bool(result.get('is_role_based', False))
#     email_obj.sendability = classify_sendability(result)

#     # Append SMTP debug info
#     smtp_code = result.get('smtp_code')
#     smtp_msg = result.get('smtp_message')
#     if smtp_code or smtp_msg:
#         extra_parts = []
#         if smtp_code:
#             extra_parts.append(f"SMTP code: {smtp_code}")
#         if smtp_msg:
#             extra_parts.append(f"SMTP msg: {smtp_msg}")
#         email_obj.reason = (email_obj.reason or '') + " | " + " ; ".join(extra_parts)

#     email_obj.save()

#     # --- Update session counts ---
#     session_id = email_obj.session_id
#     if session_id:
#         with transaction.atomic():
#             sess = ValidationSession.objects.select_for_update().get(
#                 id=session_id,
#                 user_id=user_id
#             )
#             sess.processed_emails = F('processed_emails') + 1

#             if email_obj.status == 'valid':
#                 sess.valid_emails = F('valid_emails') + 1
#             elif email_obj.status == 'disposable':
#                 sess.disposable_emails = F('disposable_emails') + 1
#             elif email_obj.status == 'role_based':
#                 sess.role_based_emails = F('role_based_emails') + 1
#             else:
#                 sess.invalid_emails = F('invalid_emails') + 1

#             sess.save()

#         # Step 2: Final completion check
#         latest_sess = ValidationSession.objects.get(id=session_id, user_id=user_id)
#         if not latest_sess.is_complete and latest_sess.processed_emails >= latest_sess.total_emails:
#             latest_sess.is_complete = True
#             latest_sess.save(update_fields=['is_complete'])

#     return result







from email_validator.celery import app
from .services import EmailValidatorService
from .models import ValidationSession, EmailValidation, MyUser
from django.db import transaction
from django.db.models import F
from django.db import close_old_connections


def classify_sendability(result: dict) -> str:
    """
    Map SMTP/result info to one of 'safe_to_send', 'risky', 'unknown'.
    """
    smtp_code = result.get('smtp_code')
    smtp_msg = (result.get('smtp_message') or '').lower()

    if result.get('smtp_valid'):
        return 'safe_to_send'

    risky_codes = {421, 450, 451, 452, 530, 538}
    if smtp_code in risky_codes:
        return 'risky'

    risky_terms = [
        '4.2.1', 'rate limit', 'rate-lim', 'greylist', 'greylisting',
        'blocked', 'blacklist', 'blacklisted', 'authentication required',
        'encryption required', 'refused', 'denied', 'policy', 'temporar'
    ]
    if any(term in smtp_msg for term in risky_terms):
        return 'risky'

    return 'unknown'


@app.task(bind=True)
def validate_email_task(self, email_id, user_id):
    """
    Celery task to validate a single email by ID.
    Credits are deducted here after successful validation.
    """
    close_old_connections()

    try:
        email_obj = EmailValidation.objects.select_related("session").get(
            id=email_id, user_id=user_id
        )
    except EmailValidation.DoesNotExist:
        return None

    try:
        user = MyUser.objects.get(id=user_id)
    except MyUser.DoesNotExist:
        return None

    service = EmailValidatorService()
    # ✅ Use service for validation only, credits NOT deducted here
    result = service.validate_email(email_obj.email)

    # --- Update email record from result ---
    email_obj.status = result.get('status', 'unknown')
    email_obj.reason = result.get('reason', '')
    email_obj.domain = result.get('domain', email_obj.domain)
    email_obj.has_mx_record = bool(result.get('has_mx_record', False))
    email_obj.smtp_valid = bool(result.get('smtp_valid', False))
    email_obj.is_disposable = bool(result.get('is_disposable', False))
    email_obj.is_role_based = bool(result.get('is_role_based', False))

    # Calculate sendability
    email_obj.sendability = classify_sendability(result)

    # Append SMTP debug info if available
    smtp_code = result.get('smtp_code')
    smtp_msg = result.get('smtp_message')
    if smtp_code or smtp_msg:
        extra_parts = []
        if smtp_code:
            extra_parts.append(f"SMTP code: {smtp_code}")
        if smtp_msg:
            extra_parts.append(f"SMTP msg: {smtp_msg}")
        email_obj.reason = (email_obj.reason or '') + " | " + " ; ".join(extra_parts)

    email_obj.save()

    # --- Deduct credits & update session counts atomically ---
    session_id = email_obj.session_id
    if session_id:
        with transaction.atomic():
            # Deduct 1 credit per validated email
            user.credits = F('credits') - 1
            user.save(update_fields=['credits'])

            sess = ValidationSession.objects.select_for_update().get(
                id=session_id, user_id=user_id
            )
            sess.processed_emails = F('processed_emails') + 1

            if email_obj.status == 'valid':
                sess.valid_emails = F('valid_emails') + 1
            elif email_obj.status == 'disposable':
                sess.disposable_emails = F('disposable_emails') + 1
            elif email_obj.is_role_based:
                sess.role_based_emails = F('role_based_emails') + 1
            else:
                sess.invalid_emails = F('invalid_emails') + 1

            sess.save()

        # --- Mark session complete if all emails processed ---
        latest_sess = ValidationSession.objects.get(id=session_id, user_id=user_id)
        if not latest_sess.is_complete and latest_sess.processed_emails >= latest_sess.total_emails:
            latest_sess.is_complete = True
            latest_sess.save(update_fields=['is_complete'])

    return result
