# Deployment Guide

Production deployment guide for Smart Season Monitor backend on Azure, AWS, or traditional servers.

---

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Environment Configuration](#environment-configuration)
3. [Deployment Options](#deployment-options)
   - [Azure App Service](#azure-app-service)
   - [AWS Elastic Beanstalk](#aws-elastic-beanstalk)
   - [Traditional Linux Server](#traditional-linux-server)
4. [Database Migration](#database-migration)
5. [Security Hardening](#security-hardening)
6. [Monitoring & Logging](#monitoring--logging)
7. [Scaling & Performance](#scaling--performance)
8. [Rollback Procedure](#rollback-procedure)

---

## Pre-Deployment Checklist

Before deploying to production:

- [ ] All 46 tests passing (`pytest --ds=config.settings.production`)
- [ ] Code reviewed and merged to main branch
- [ ] Version bumped in [CHANGELOG.md](./CHANGELOG.md)
- [ ] Security audit completed (see [Security Hardening](#security-hardening))
- [ ] Database backup strategy documented
- [ ] Production `.env` file created (not committed)
- [ ] SSL/TLS certificate obtained
- [ ] Domain DNS configured
- [ ] Monitoring alerts configured
- [ ] Runbook created for incident response

### Pre-Deployment Test

```bash
# Run full test suite in production settings
python manage.py test --settings=config.settings.production

# Or with pytest
pytest --ds=config.settings.production -v
```

---

## Environment Configuration

### Production .env File

Create `.env.production` (never commit to Git):

```env
# Django Configuration
DEBUG=False
SECRET_KEY=your-very-long-random-secret-key
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,api.yourdomain.com

# PostgreSQL Database (production instance)
DB_ENGINE=django.db.backends.postgresql
DB_NAME=smartseason_prod
DB_USER=smartseason_db_user
DB_PASSWORD=very-strong-password-min-16-chars
DB_HOST=db.yourdomain.com
DB_PORT=5432

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_BROWSER_XSS_FILTER=True
SECURE_CONTENT_SECURITY_POLICY={'default-src': ("'self'",)}

# CORS - Frontend domain only
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/smartseason/django.log

# Email (for error notifications)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
ADMIN_EMAIL=admin@yourdomain.com

# Sentry (error tracking, optional)
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
```

### Config Settings for Production

Update `config/settings/production.py`:

```python
import os
from .base import *

# Security
DEBUG = False
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "").split(",")
SECRET_KEY = os.getenv("SECRET_KEY")

# HTTPS/SSL
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': '/var/log/smartseason/django.log',
            'formatter': 'verbose',
        },
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
}

# Database - production instance
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'ATOMIC_REQUESTS': True,  # Each request is a transaction
        'CONN_MAX_AGE': 600,  # Connection pooling
    }
}

# Caching (optional, for performance)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/1'),
    }
}

# Static files
STATIC_ROOT = '/var/www/smartseason/static/'
STATIC_URL = '/static/'

# Sentry Integration (optional)
if SENTRY_DSN := os.getenv('SENTRY_DSN'):
    import sentry_sdk
    sentry_sdk.init(dsn=SENTRY_DSN, traces_sample_rate=0.1)
```

---

## Deployment Options

### Azure App Service

Deploy to Azure App Service with PostgreSQL Database for PostgreSQL.

#### Prerequisites

```bash
# Install Azure CLI
curl https://aka.ms/installazurecliwindows -O
./AzureCLI.msi  # Windows

# Or via Homebrew (macOS)
brew install azure-cli

# Or via apt (Linux)
sudo apt-get install azure-cli

# Login
az login
```

#### Step 1: Create Resource Group

```bash
az group create \
  --name smartseason-rg \
  --location eastus
```

#### Step 2: Create PostgreSQL Database

```bash
az postgres server create \
  --resource-group smartseason-rg \
  --name smartseason-db \
  --location eastus \
  --admin-user smartseason_admin \
  --admin-password YourStrongPassword123! \
  --sku-name B_Gen5_2 \
  --storage-size 51200 \
  --ssl-enforcement ENABLED \
  --minimal-tls-version TLS1_2
```

#### Step 3: Create App Service Plan

```bash
az appservice plan create \
  --name smartseason-plan \
  --resource-group smartseason-rg \
  --sku B2 \
  --is-linux
```

#### Step 4: Create Web App

```bash
az webapp create \
  --resource-group smartseason-rg \
  --plan smartseason-plan \
  --name smartseason-api \
  --runtime "python|3.11"
```

#### Step 5: Configure Environment Variables

```bash
az webapp config appsettings set \
  --resource-group smartseason-rg \
  --name smartseason-api \
  --settings \
    DEBUG=False \
    SECRET_KEY="your-secret-key" \
    ALLOWED_HOSTS="smartseason-api.azurewebsites.net" \
    DB_HOST="smartseason-db.postgres.database.azure.com" \
    DB_NAME="smartseason_prod" \
    DB_USER="smartseason_admin@smartseason-db" \
    DB_PASSWORD="YourStrongPassword123!"
```

#### Step 6: Deploy from Git

```bash
az webapp up \
  --resource-group smartseason-rg \
  --name smartseason-api \
  --location eastus \
  --runtime "python|3.11"
```

---

### AWS Elastic Beanstalk

Deploy to AWS Elastic Beanstalk with RDS PostgreSQL.

#### Prerequisites

```bash
# Install AWS CLI
pip install awscli

# Configure credentials
aws configure
# Enter: Access Key, Secret Key, Region (us-east-1), Output (json)
```

#### Step 1: Create Elastic Beanstalk Application

```bash
# Install EB CLI
pip install awsebcli

# Initialize
eb init -p "Python 3.11 running on 64bit Amazon Linux 2" smartseason-api --region us-east-1

# Create environment
eb create smartseason-prod --instance-type t3.small
```

#### Step 2: Configure Environment

Create `.ebextensions/django.config`:

```yaml
container_commands:
  01_migrate:
    command: "source /var/app/venv/*/bin/activate && python manage.py migrate --settings=config.settings.production"
    leader_only: true

option_settings:
  aws:elasticbeanstalk:container:python:
    WSGIPath: config.wsgi:application
  aws:elasticbeanstalk:application:environment:
    DJANGO_SETTINGS_MODULE: config.settings.production
    PYTHONPATH: /var/app/current:$PYTHONPATH
  aws:autoscaling:launchconfiguration:
    InstanceType: t3.small
```

#### Step 3: Deploy

```bash
eb setenv \
  DEBUG=False \
  SECRET_KEY="your-secret-key" \
  DB_HOST="smartseason-db.cxxxxxx.us-east-1.rds.amazonaws.com" \
  DB_NAME="smartseason_prod" \
  DB_USER="admin" \
  DB_PASSWORD="YourPassword123!"

eb deploy smartseason-prod
```

---

### Traditional Linux Server

Deploy to a traditional Linux server (Ubuntu 20.04+).

#### Step 1: SSH into Server

```bash
ssh -i your-key.pem ubuntu@your-server-ip
```

#### Step 2: Install System Dependencies

```bash
sudo apt update
sudo apt install -y python3.11 python3.11-venv python3.11-dev
sudo apt install -y postgresql-client postgresql-contrib
sudo apt install -y nginx supervisor
```

#### Step 3: Clone Repository

```bash
cd /var/www
sudo git clone https://github.com/Chiqo-ke/smart-season-monitor.git
cd smart-season-monitor/backend/smartseason
```

#### Step 4: Setup Python Virtual Environment

```bash
sudo python3.11 -m venv /var/www/smartseason/.venv
sudo /var/www/smartseason/.venv/bin/pip install -r requirements.txt
```

#### Step 5: Configure Environment

```bash
sudo cp .env.example .env
sudo nano .env  # Edit with production values
sudo chown www-data:www-data .env
sudo chmod 600 .env
```

#### Step 6: Collect Static Files

```bash
sudo /var/www/smartseason/.venv/bin/python manage.py collectstatic \
  --settings=config.settings.production \
  --noinput
```

#### Step 7: Run Migrations

```bash
sudo /var/www/smartseason/.venv/bin/python manage.py migrate \
  --settings=config.settings.production
```

#### Step 8: Configure Supervisor (Process Manager)

Create `/etc/supervisor/conf.d/smartseason.conf`:

```ini
[program:smartseason]
command=/var/www/smartseason/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 4 --timeout 120
directory=/var/www/smartseason/backend/smartseason
user=www-data
autostart=true
autorestart=true
stopasgroup=true
startsecs=10
stopwaitsecs=10
stdout_logfile=/var/log/smartseason/gunicorn.log
stderr_logfile=/var/log/smartseason/gunicorn_err.log
```

Start supervisor:
```bash
sudo service supervisor start
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start smartseason
```

#### Step 9: Configure Nginx (Reverse Proxy)

Create `/etc/nginx/sites-available/smartseason`:

```nginx
upstream smartseason_app {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    client_max_body_size 10M;
    
    location /static/ {
        alias /var/www/smartseason/static/;
    }
    
    location / {
        proxy_pass http://smartseason_app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/smartseason /etc/nginx/sites-enabled/
sudo nginx -t
sudo service nginx restart
```

#### Step 10: Setup SSL (Let's Encrypt)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot certonly --nginx -d yourdomain.com -d www.yourdomain.com
```

---

## Database Migration

### Migration Checklist

Before migrating production data:

1. **Backup existing database**
   ```bash
   pg_dump smartseason > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

2. **Test migration on staging**
   ```bash
   # Restore backup to staging environment
   psql smartseason_staging < backup_20260421.sql
   
   # Run migrations
   python manage.py migrate --settings=config.settings.staging
   
   # Run tests
   pytest --ds=config.settings.staging -v
   ```

3. **Schedule downtime window**
   - Deploy during low-traffic period
   - Notify users of maintenance window

4. **Run migrations in production**
   ```bash
   python manage.py migrate --settings=config.settings.production
   ```

5. **Verify data integrity**
   ```bash
   python manage.py shell --settings=config.settings.production
   # Run checks: User.objects.count(), Field.objects.count(), etc.
   ```

---

## Security Hardening

### Essential Security Settings

```python
# In config/settings/production.py

# Force HTTPS
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# HSTS (HTTP Strict Transport Security)
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Cookies
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_TRUSTED_ORIGINS = ["https://yourdomain.com"]

# Security Headers
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_SECURITY_POLICY = {
    'default-src': ("'self'",),
    'script-src': ("'self'",),
    'style-src': ("'self'", "'unsafe-inline'"),
}

# Password Validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Rate Limiting
REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
        'login': '10/minute',
    }
}
```

### Database Security

```bash
# Create restricted database user (not superuser)
sudo -u postgres psql

CREATE USER smartseason_user WITH PASSWORD 'strong-password';
GRANT CONNECT ON DATABASE smartseason TO smartseason_user;
GRANT USAGE ON SCHEMA public TO smartseason_user;
GRANT CREATE ON SCHEMA public TO smartseason_user;
GRANT ALL ON ALL TABLES IN SCHEMA public TO smartseason_user;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO smartseason_user;

\q
```

### Firewall Rules

```bash
# Allow only necessary ports
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw deny 8000/tcp  # Block direct Django access
sudo ufw enable
```

---

## Monitoring & Logging

### Application Logging

All errors and warnings logged to files:

```python
# config/settings/production.py

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/smartseason/django.log',
            'maxBytes': 1024 * 1024 * 10,  # 10 MB
            'backupCount': 10,
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
        },
    },
}
```

### Error Tracking (Sentry)

```bash
# Install Sentry SDK
pip install sentry-sdk

# Configure in settings/production.py
import sentry_sdk
sentry_sdk.init(
    dsn=os.getenv('SENTRY_DSN'),
    traces_sample_rate=0.1,  # 10% of transactions
    profiles_sample_rate=0.1,
)
```

### Health Check Endpoint

```python
# urls.py
path('api/v1/health/', HealthCheckView.as_view(), name='health-check'),
```

```python
# views.py
class HealthCheckView(APIView):
    """Endpoint for load balancer health checks."""
    permission_classes = [AllowAny]
    
    def get(self, request):
        return Response({
            'status': 'ok',
            'timestamp': timezone.now(),
        })
```

---

## Scaling & Performance

### Database Connection Pooling

```python
# config/settings/production.py

DATABASES = {
    'default': {
        # ...
        'CONN_MAX_AGE': 600,  # Keep connections for 10 minutes
        'OPTIONS': {
            'options': '-c default_transaction_isolation=read_committed'
        }
    }
}

# Use pgBouncer for advanced pooling
# https://www.pgbouncer.org/
```

### Caching

```python
# Cache API responses
from django.views.decorators.cache import cache_page

@cache_page(60 * 5)  # Cache for 5 minutes
def dashboard_view(request):
    ...
```

### CDN for Static Files

```python
# config/settings/production.py

# Use CloudFront (AWS) or Azure CDN
STATIC_URL = 'https://cdn.yourdomain.com/static/'
MEDIA_URL = 'https://cdn.yourdomain.com/media/'
```

---

## Rollback Procedure

If deployment fails or causes issues:

### Immediate Rollback (< 5 minutes)

```bash
# Revert to previous Git commit
git revert HEAD
git push origin main

# Re-deploy previous version
eb deploy smartseason-prod  # or eb deploy for App Service
```

### Database Rollback

```bash
# Restore from backup
psql smartseason < backup_20260421_101500.sql

# Or use point-in-time recovery (cloud providers)
# Azure: Restore to point in time via portal
# AWS: Use RDS restore to point-in-time
```

### Manual Verification

```bash
# Test endpoints
curl https://api.yourdomain.com/api/v1/auth/login/ \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@test.com","password":"test"}'

# Check logs
tail -f /var/log/smartseason/django.log

# Run health check
curl https://api.yourdomain.com/api/v1/health/
```

---

## Post-Deployment Checklist

After deployment:

- [ ] Health check endpoint returns 200
- [ ] API endpoints responding normally
- [ ] Database migrations applied successfully
- [ ] Static files served correctly
- [ ] SSL certificate valid (https://yourdomain.com)
- [ ] Logs showing no errors
- [ ] Monitoring alerts configured
- [ ] Backup jobs running
- [ ] DNS records verified
- [ ] Email notifications working

---

## Additional Resources

- [Django Deployment Checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/)
- [Azure App Service Documentation](https://docs.microsoft.com/en-us/azure/app-service/)
- [AWS Elastic Beanstalk Guide](https://docs.aws.amazon.com/elasticbeanstalk/)
- [Nginx Configuration Guide](https://nginx.org/en/docs/)
- [PostgreSQL Backup & Restore](https://www.postgresql.org/docs/current/backup.html)
