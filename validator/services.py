# import dns.resolver
# import smtplib
# from django.conf import settings
# from .models import DisposableEmailDomain
# from django.db import transaction


# class EmailValidatorService:
#     def __init__(self):
#         self.timeout = getattr(settings, 'EMAIL_VALIDATION_TIMEOUT', 10)

#     def validate_email(self, email):
#         """
#         Validate an email address step-by-step.
#         Returns dict with all details.
#         """
#         result = self._init_result(email)

#         # Step 1: Syntax Check
#         try:
#             local_part, domain = email.split('@')
#             result['domain'] = domain.lower()
#         except ValueError:
#             return self._set_status(result, "syntax_error", "Invalid email syntax")

#         # Step 2: Role-based Check
#         if local_part.lower() in {'admin', 'support', 'info', 'sales', 'contact'}:
#             result['is_role_based'] = True
#             return self._set_status(result, "role_based", "Role-based email address")

#         # Step 3: Disposable Domain Check (from DB - manual list only)
#         if DisposableEmailDomain.objects.filter(domain=result['domain']).exists():
#             result['is_disposable'] = True
#             return self._set_status(result, "disposable", "Domain found in disposable list")

#         # Step 4: MX Record Check
#         try:
#             mx_records = self._get_mx_records(result['domain'])
#             if mx_records:
#                 result['has_mx_record'] = True
#             else:
#                 self._mark_disposable(result, "No MX records - marked disposable")
#                 return result
#         except Exception as e:
#             self._mark_disposable(result, f"MX lookup failed: {str(e)}")
#             return result

#         # Step 5: SMTP Validation
#         smtp_valid, smtp_code, smtp_message = self._validate_smtp(email, mx_records)
#         result.update({
#             'smtp_valid': smtp_valid,
#             'smtp_code': smtp_code,
#             'smtp_message': smtp_message
#         })

#         if smtp_valid:
#             return self._set_status(result, "valid", "Email is valid and SMTP accepted")
#         else:
#             return self._set_status(result, "invalid", smtp_message or "SMTP validation failed")

#     def _init_result(self, email):
#         """Initialize result dictionary."""
#         return {
#             'email': email,
#             'status': 'unknown',
#             'reason': '',
#             'domain': '',
#             'has_mx_record': False,
#             'smtp_valid': False,
#             'is_disposable': False,
#             'is_role_based': False,
#             'smtp_code': None,
#             'smtp_message': None
#         }

#     def _set_status(self, result, status, reason):
#         """Update status and reason in result."""
#         result['status'] = status
#         result['reason'] = reason
#         return result

#     @transaction.atomic
#     def _mark_disposable(self, result, reason):
#         """Mark domain as disposable in result only (no auto DB insert)."""
#         result['is_disposable'] = True
#         self._set_status(result, "disposable", reason)

#     def _get_mx_records(self, domain):
#         """Fetch MX records for the given domain."""
#         try:
#             answers = dns.resolver.resolve(domain, 'MX')
#             return [r.exchange.to_text() for r in answers]
#         except Exception:
#             return []

#     def _validate_smtp(self, email, mx_records):
#         """Validate email via SMTP without sending actual email."""
#         if not mx_records:
#             return False, None, "No MX records"

#         mx_host = mx_records[0].split()[-1].rstrip('.')

#         try:
#             server = smtplib.SMTP(timeout=self.timeout)
#             try:
#                 server.connect(mx_host, 25)
#             except Exception:
#                 server.connect(mx_host)

#             try:
#                 server.ehlo()
#             except Exception:
#                 try:
#                     server.helo('mail.keddyzerobouncevelidetor.com')
#                 except Exception:
#                     pass

#             server.mail('info@keddyzerobouncevelidetor.com')
#             code, message = server.rcpt(email)
#             try:
#                 server.quit()
#             except Exception:
#                 pass

#             if isinstance(message, bytes):
#                 message = message.decode(errors='ignore') if message else ""

#             smtp_code = int(code) if code else None

#             if smtp_code == 250:
#                 return True, smtp_code, message or "Email accepted"
#             elif smtp_code in (421, 450, 451, 452):
#                 return False, smtp_code, message or f"Temporary failure ({smtp_code})"
#             else:
#                 return False, smtp_code, message or f"Rejected ({smtp_code})"

#         except smtplib.SMTPConnectError as e:
#             return False, None, f"SMTPConnectError: {str(e)}"
#         except smtplib.SMTPServerDisconnected as e:
#             return False, None, f"SMTPServerDisconnected: {str(e)}"
#         except Exception as e:
#             return False, None, f"SMTP error: {str(e)}"







import dns.resolver
import smtplib
from django.conf import settings
from django.db import transaction
from .models import DisposableEmailDomain, EmailValidation, ValidationSession, MyUser


class EmailValidatorService:
    def __init__(self):
        self.timeout = getattr(settings, 'EMAIL_VALIDATION_TIMEOUT', 10)

    @transaction.atomic
    def validate_and_save(self, user: MyUser, session: ValidationSession, email: str):
        """
        Validate email + deduct credits + save results to DB.
        Returns EmailValidation object.
        """
        # 🔑 Step 0: Credit check
        if user.credits <= 0:
            raise ValueError("Insufficient credits. Please recharge to continue.")

        # Run normal validation
        result = self.validate_email(email)


        # Determine sendability
        if result["status"] == "valid":
            sendability = "safe_to_send"
        elif result["status"] in ("invalid", "disposable", "role_based", "syntax_error", "no_mx", "smtp_failed"):
            sendability = "risky"
        else:
            sendability = "unknown"

        # Save to EmailValidation table
        ev = EmailValidation.objects.create(
            user=user,
            session=session,
            email=result["email"],
            status=result["status"],
            reason=result["reason"],
            domain=result.get("domain", ""),
            has_mx_record=result.get("has_mx_record", False),
            smtp_valid=result.get("smtp_valid", False),
            is_disposable=result.get("is_disposable", False),
            is_role_based=result.get("is_role_based", False),
            extra_data={
                "smtp_code": result.get("smtp_code"),
                "smtp_message": result.get("smtp_message"),
            },
            sendability=sendability,
        )

        # Update session counters
        session.processed_emails += 1
        if result["status"] == "valid":
            session.valid_emails += 1
        elif result["status"] == "invalid":
            session.invalid_emails += 1
        elif result["status"] == "disposable":
            session.disposable_emails += 1
        elif result["status"] == "role_based":
            session.role_based_emails += 1
        session.save(update_fields=[
            "processed_emails",
            "valid_emails",
            "invalid_emails",
            "disposable_emails",
            "role_based_emails"
        ])

        return ev

    # ------------------------------
    # Original validation methods
    # ------------------------------

    def validate_email(self, email):
        """Run step-by-step validation and return dict"""
        result = self._init_result(email)

        # Step 1: Syntax Check
        try:
            local_part, domain = email.split('@')
            result['domain'] = domain.lower()
        except ValueError:
            return self._set_status(result, "syntax_error", "Invalid email syntax")

        # Step 2: Role-based Check
        if local_part.lower() in {'admin', 'support', 'info', 'sales', 'contact'}:
            result['is_role_based'] = True
            return self._set_status(result, "role_based", "Role-based email address")

        # Step 3: Disposable Domain Check
        if DisposableEmailDomain.objects.filter(domain=result['domain']).exists():
            result['is_disposable'] = True
            return self._set_status(result, "disposable", "Domain found in disposable list")

        # Step 4: MX Record Check
        try:
            mx_records = self._get_mx_records(result['domain'])
            if mx_records:
                result['has_mx_record'] = True
            else:
                self._mark_disposable(result, "No MX records - marked disposable")
                return result
        except Exception as e:
            self._mark_disposable(result, f"MX lookup failed: {str(e)}")
            return result

        # Step 5: SMTP Validation
        smtp_valid, smtp_code, smtp_message = self._validate_smtp(email, mx_records)
        result.update({
            'smtp_valid': smtp_valid,
            'smtp_code': smtp_code,
            'smtp_message': smtp_message
        })

        if smtp_valid:
            return self._set_status(result, "valid", "Email is valid and SMTP accepted")
        else:
            return self._set_status(result, "invalid", smtp_message or "SMTP validation failed")

    def _init_result(self, email):
        return {
            'email': email,
            'status': 'unknown',
            'reason': '',
            'domain': '',
            'has_mx_record': False,
            'smtp_valid': False,
            'is_disposable': False,
            'is_role_based': False,
            'smtp_code': None,
            'smtp_message': None
        }

    def _set_status(self, result, status, reason):
        result['status'] = status
        result['reason'] = reason
        return result

    def _mark_disposable(self, result, reason):
        result['is_disposable'] = True
        self._set_status(result, "disposable", reason)

    def _get_mx_records(self, domain):
        try:
            answers = dns.resolver.resolve(domain, 'MX')
            return [r.exchange.to_text() for r in answers]
        except Exception:
            return []

    def _validate_smtp(self, email, mx_records):
        if not mx_records:
            return False, None, "No MX records"

        mx_host = mx_records[0].split()[-1].rstrip('.')

        try:
            server = smtplib.SMTP(timeout=self.timeout)
            try:
                server.connect(mx_host, 25)
            except Exception:
                server.connect(mx_host)

            try:
                server.ehlo()
            except Exception:
                try:
                    server.helo('mail.keddyzerobouncevelidetor.com')
                except Exception:
                    pass

            server.mail('info@keddyzerobouncevelidetor.com')
            code, message = server.rcpt(email)
            try:
                server.quit()
            except Exception:
                pass

            if isinstance(message, bytes):
                message = message.decode(errors='ignore') if message else ""

            smtp_code = int(code) if code else None

            if smtp_code == 250:
                return True, smtp_code, message or "Email accepted"
            elif smtp_code in (421, 450, 451, 452):
                return False, smtp_code, message or f"Temporary failure ({smtp_code})"
            else:
                return False, smtp_code, message or f"Rejected ({smtp_code})"

        except smtplib.SMTPConnectError as e:
            return False, None, f"SMTPConnectError: {str(e)}"
        except smtplib.SMTPServerDisconnected as e:
            return False, None, f"SMTPServerDisconnected: {str(e)}"
        except Exception as e:
            return False, None, f"SMTP error: {str(e)}"

