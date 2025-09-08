from django.core.management.base import BaseCommand
import requests
from validator.models import DisposableEmailDomain  # 'validator' को अपने app name से बदलें

class Command(BaseCommand):
    help = 'Updates disposable email domains from GitHub'

    def handle(self, *args, **options):
        url = "https://raw.githubusercontent.com/martenson/disposable-email-domains/master/disposable_email_blocklist.conf"
        
        try:
            response = requests.get(url)
            response.raise_for_status()
            
            domains = response.text.splitlines()
            existing_domains = set(DisposableEmailDomain.objects.values_list('domain', flat=True))
            
            new_domains = [domain.strip() for domain in domains if domain.strip() and not domain.startswith('#')]
            
            created_count = 0
            for domain in new_domains:
                if domain not in existing_domains:
                    DisposableEmailDomain.objects.create(domain=domain)
                    created_count += 1
            
            self.stdout.write(self.style.SUCCESS(f'Successfully updated domains. Added {created_count} new domains.'))
            
        except requests.exceptions.RequestException as e:
            self.stdout.write(self.style.ERROR(f'Failed to fetch domains: {e}'))