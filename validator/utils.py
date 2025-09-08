# # units.py

# import dns.resolver
# from .models import DisposableEmailDomain

# def has_mx_record(domain: str) -> bool:
#     """
#     Check if a domain has MX records.
#     Returns True if MX exists, False otherwise.
#     """
#     try:
#         dns.resolver.resolve(domain, 'MX')
#         return True
#     except dns.resolver.NoAnswer:
#         return False
#     except dns.resolver.NXDOMAIN:
#         return False
#     except dns.exception.DNSException:
#         return False


# def update_disposable_if_no_mx(email: str) -> bool:
#     """
#     Check MX record for email's domain.
#     If no MX found, add domain to DisposableEmailDomain table.
#     Returns True if MX exists, False otherwise.
#     """
#     try:
#         domain = email.split('@')[1].lower()

#         # MX record check
#         if not has_mx_record(domain):
#             # Save to DB if not already present
#             if not DisposableEmailDomain.objects.filter(domain=domain).exists():
#                 DisposableEmailDomain.objects.create(domain=domain)
#                 print(f"[INFO] Domain added to disposable list: {domain}")
#             else:
#                 print(f"[INFO] Domain already exists in disposable list: {domain}")
#             return False  # MX fail hua
#         return True  # MX pass hua
#     except IndexError:
#         return False
