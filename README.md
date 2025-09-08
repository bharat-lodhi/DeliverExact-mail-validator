# Django Email Validator

A comprehensive email validation web application built with Django, similar to ZeroBounce. This application provides single and bulk email validation with advanced checking capabilities including syntax validation, MX record verification, SMTP validation, disposable email detection, and role-based email identification.

## Features

### Core Validation Features
- **Syntax Validation**: Advanced regex-based email format validation
- **Domain/MX Record Check**: Verify domain exists and can receive emails
- **Real-time SMTP Verification**: Mailbox validation without sending actual emails
- **Disposable Email Detection**: Identify temporary/disposable email services
- **Role-based Email Detection**: Flag role-based emails (admin@, support@, etc.)
- **Comprehensive Results**: Clear status and detailed reasons for each validation

### Validation Methods
- **Single Email**: Validate individual email addresses with instant results
- **Bulk File Upload**: Upload CSV or Excel files with up to 1,000 emails
- **Bulk Paste**: Copy and paste multiple emails for quick validation

### Results & Export
- **Detailed Summary**: Total, valid, invalid, disposable, and role-based counts
- **Success Rate Calculation**: Percentage of valid emails
- **CSV Export**: Download complete results for further analysis
- **Sortable Tables**: Filter and search through validation results

### User Interface
- **Mobile-Responsive**: Clean, professional design that works on all devices
- **Real-time Feedback**: Progress indicators and validation status updates
- **Intuitive Navigation**: Easy-to-use interface with clear visual hierarchy

## Technology Stack

- **Backend**: Django 4.2.7 (Python web framework)
- **Frontend**: Bootstrap 5.3.0 with custom CSS
- **Database**: SQLite (default, easily configurable for PostgreSQL/MySQL)
- **File Processing**: Pandas and OpenPyXL for Excel/CSV handling
- **DNS Resolution**: dnspython for MX record checking
- **Email Validation**: Custom SMTP validation service

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)
- Virtual environment (recommended)

### Installation Steps

1. **Clone the repository**:
```bash
git clone <repository-url>
cd email-validator
```

2. **Create and activate virtual environment**:
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Environment Configuration**:
Create a `.env` file in the project root (optional):
```bash
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

5. **Database Setup**:
```bash
python manage.py makemigrations
python manage.py migrate
```
<!-- python manage.py update_disposable_domains -->
6. **Create Superuser** (optional):
```bash
python manage.py createsuperuser
```

7. **Run the Development Server**:
```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## Usage Examples

### Single Email Validation
1. Navigate to the "Single Email" section
2. Enter an email address (e.g., `john@example.com`)
3. Click "Validate Email"
4. View detailed validation results including:
   - Email status (Valid, Invalid, Disposable, etc.)
   - Domain information
   - MX record status
   - SMTP validation results
   - Detailed reason for the validation outcome

### Bulk File Upload
1. Go to "Bulk Upload" section
2. Prepare your file:
   - **CSV format**: Include email addresses in the first column or a column named "email"
   - **Excel format**: Same structure as CSV
3. Upload the file (max 10MB, 1,000 emails)
4. View results summary and detailed table
5. Download results as CSV

**Example CSV structure**:
```csv
email
john@example.com
jane@company.org
admin@website.net
support@business.com
```

### Bulk Paste Validation
1. Navigate to "Bulk Paste" section
2. Paste emails in any of these formats:
   ```
   # Line-separated
   john@example.com
   jane@company.org
   
   # Comma-separated
   john@example.com, jane@company.org
   
   # Space-separated
   john@example.com jane@company.org
   ```
3. Click "Validate Emails"
4. Review results and export if needed

## Validation Process Details

### 1. Syntax Validation
- Uses advanced regex pattern: `^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$`
- Checks for proper email format structure
- Validates local part and domain format

### 2. Role-based Detection
Identifies emails with common role-based prefixes:
- Administrative: admin, administrator, postmaster, webmaster
- Support: support, help, service
- Marketing: marketing, sales, info, contact
- Technical: noreply, no-reply, donotreply
- Security: abuse, security, privacy, legal

### 3. Disposable Email Detection
- Fetches updated list from GitHub repository
- Checks against 1000+ known disposable domains
- Includes popular services like: 10minutemail.com, guerrillamail.com, mailinator.com
- Falls back to local list if external source unavailable

### 4. MX Record Verification
- Performs DNS lookup for mail exchange records
- Verifies domain can receive emails
- Returns detailed MX record information

### 5. SMTP Validation
- Connects to mail server without sending emails
- Performs SMTP handshake and recipient verification
- Handles various SMTP response codes:
  - 250: Email accepted (valid)
  - 450-452: Temporary failures
  - 550+: Permanent failures (invalid)

## Updating Domain Lists

### Disposable Domains
The application automatically fetches updated disposable domain lists from:
```
https://raw.githubusercontent.com/martenson/disposable-email-domains/master/disposable_email_blocklist.conf
```

To manually update or add custom disposable domains:
1. Edit `validator/services.py`
2. Add domains to the `common_disposable` list in `_load_disposable_domains()` method

### Role-based Prefixes
To add custom role-based prefixes:
1. Edit `validator/services.py`
2. Add prefixes to the list in `_get_role_based_prefixes()` method

## Configuration

### Settings
Key configuration options in `settings.py`:

```python
# Email validation timeout (seconds)
EMAIL_VALIDATION_TIMEOUT = 10

# Maximum emails per bulk validation
MAX_BULK_EMAILS = 1000

# File upload limits
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
```

### Database
Default configuration uses SQLite. For production, configure PostgreSQL or MySQL:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'email_validator',
        'USER': 'your_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## Security & Privacy

### Data Handling
- **No Email Storage**: Email addresses are temporarily stored during validation sessions
- **Secure Processing**: All validation happens server-side
- **Session Management**: Results are tied to unique session IDs
- **Data Cleanup**: Implement regular cleanup of old validation sessions

### SMTP Security
- **No Email Sending**: SMTP validation only checks mailbox existence
- **Connection Timeouts**: Prevents hanging connections
- **Error Handling**: Graceful handling of SMTP server issues

### File Upload Security
- **File Type Validation**: Only CSV and Excel files accepted
- **Size Limits**: Maximum 10MB file uploads
- **Content Validation**: Files are parsed and validated before processing

### Recommendations for Production

1. **Environment Variables**: Use `.env` file for sensitive settings
2. **HTTPS**: Always use SSL/TLS in production
3. **Rate Limiting**: Implement API rate limiting for bulk operations
4. **Database Backups**: Regular backup of validation sessions if needed
5. **Monitoring**: Log validation activities for analysis
6. **Cleanup Jobs**: Schedule regular cleanup of old sessions

## API Endpoints

The application provides web interface endpoints:

- `/` - Home page with features overview
- `/single/` - Single email validation form
- `/bulk-file/` - Bulk file upload form
- `/bulk-paste/` - Bulk paste validation form
- `/results/<session_id>/` - View validation results
- `/download/<session_id>/` - Download results as CSV

## Troubleshooting

### Common Issues

1. **SMTP Timeouts**:
   - Increase `EMAIL_VALIDATION_TIMEOUT` in settings
   - Some mail servers may block validation attempts

2. **File Upload Errors**:
   - Check file format (CSV/Excel only)
   - Verify file size (max 10MB)
   - Ensure proper email column structure

3. **DNS Resolution Issues**:
   - Verify internet connection for MX lookups
   - Some domains may not have proper MX records

4. **High Memory Usage**:
   - Reduce `MAX_BULK_EMAILS` for large batches
   - Process files in smaller chunks

### Performance Optimization

1. **Database Indexing**: Add indexes for frequent queries
2. **Caching**: Implement Redis for caching validation results
3. **Async Processing**: Use Celery for large bulk validations
4. **CDN**: Use CDN for static files in production

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make changes and add tests
4. Commit changes: `git commit -am 'Add feature'`
5. Push to branch: `git push origin feature-name`
6. Submit a pull request

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Support

For support or questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review Django documentation for framework-specific issues

## Disclaimer

This email validation service is provided as-is. While we strive for accuracy, email validation can have limitations due to:
- SMTP server configurations
- Network restrictions
- Rate limiting by email providers
- Temporary server issues

Always test with your specific use case and consider implementing fallback mechanisms for critical applications.